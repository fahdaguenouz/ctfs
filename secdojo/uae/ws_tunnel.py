#!/usr/bin/env python3
"""IP-over-WebSocket tunnel for the UAE CTF challenge.
Sends raw IP packets through a WebSocket VPN to reach 10.0.0.8.
Uses a raw TCP implementation to make HTTP requests through the tunnel.
"""
import websocket
import struct
import os
import time
import threading
import random

class IPOverWS:
    def __init__(self, ws_url, src_ip='10.0.0.1'):
        self.ws_url = ws_url
        self.src_ip = src_ip
        self.ws = None

    def connect(self):
        self.ws = websocket.create_connection(self.ws_url, timeout=15)
        welcome = self.ws.recv()
        print(f'[+] {welcome}')
        return self

    def close(self):
        if self.ws:
            self.ws.close()

    def _ip_checksum(self, data):
        s = 0
        for i in range(0, len(data), 2):
            if i + 1 < len(data):
                s += (data[i] << 8) + data[i+1]
            else:
                s += data[i] << 8
        s = (s >> 16) + (s & 0xffff)
        s += s >> 16
        return (~s) & 0xffff

    def _build_ip_header(self, dst_ip, protocol, payload_len, identification=None):
        if identification is None:
            identification = random.randint(0, 65535)
        src = bytes(int(x) for x in self.src_ip.split('.'))
        dst = bytes(int(x) for x in dst_ip.split('.'))
        total_length = 20 + payload_len

        header = struct.pack('!BBHHHBBH4s4s',
            0x45, 0, total_length, identification,
            0x4000, 64, protocol, 0, src, dst)
        cksum = self._ip_checksum(header)
        header = struct.pack('!BBHHHBBH4s4s',
            0x45, 0, total_length, identification,
            0x4000, 64, protocol, cksum, src, dst)
        return header

    def _build_tcp_segment(self, dst_ip, src_port, dst_port, seq, ack, flags, data=b'', window=65535):
        src = bytes(int(x) for x in self.src_ip.split('.'))
        dst = bytes(int(x) for x in dst_ip.split('.'))
        data_offset = 5  # 20 bytes, no options
        offset_flags = (data_offset << 12) | flags

        tcp_header = struct.pack('!HHIIHHH',
            src_port, dst_port, seq, ack, offset_flags, window, 0)
        # Pad to include urgent pointer
        tcp_header += struct.pack('!H', 0)

        # Pseudo header for checksum
        pseudo = struct.pack('!4s4sBBH', src, dst, 0, 6, len(tcp_header) + len(data))
        cksum_data = pseudo + tcp_header + data
        if len(cksum_data) % 2:
            cksum_data += b'\x00'
        cksum = self._ip_checksum(cksum_data)

        tcp_header = struct.pack('!HHIIHHH',
            src_port, dst_port, seq, ack, offset_flags, window, cksum)
        tcp_header += struct.pack('!H', 0)

        return tcp_header + data

    def send_ip(self, dst_ip, protocol, payload):
        ip_header = self._build_ip_header(dst_ip, protocol, len(payload))
        packet = ip_header + payload
        self.ws.send_binary(packet)

    def recv_ip(self, timeout=5):
        self.ws.settimeout(timeout)
        try:
            opcode, data = self.ws.recv_data()
            if opcode == 2 and len(data) >= 20:
                return data
            return None
        except websocket.WebSocketTimeoutException:
            return None

    def tcp_connect_and_send(self, dst_ip, dst_port, http_request, timeout=10):
        """Full TCP handshake + send data + receive response."""
        src_port = random.randint(40000, 60000)
        seq = random.randint(0, 2**31)
        SYN = 0x02
        ACK = 0x10
        FIN = 0x01
        PSH = 0x08

        # SYN
        syn_seg = self._build_tcp_segment(dst_ip, src_port, dst_port, seq, 0, SYN)
        self.send_ip(dst_ip, 6, syn_seg)
        seq += 1

        # Receive SYN-ACK
        synack = self.recv_ip(timeout=5)
        if synack is None:
            print('[-] No SYN-ACK received')
            return None

        ip_hdr_len = (synack[0] & 0x0f) * 4
        tcp_data = synack[ip_hdr_len:]
        if len(tcp_data) < 20:
            print('[-] TCP segment too short')
            return None

        srv_seq = struct.unpack('!I', tcp_data[4:8])[0]
        srv_ack = struct.unpack('!I', tcp_data[8:12])[0]
        tcp_flags = struct.unpack('!H', tcp_data[12:14])[0] & 0x3f

        if not (tcp_flags & SYN and tcp_flags & ACK):
            print(f'[-] Expected SYN-ACK, got flags=0x{tcp_flags:02x}')
            return None

        srv_seq += 1  # SYN consumes one seq number

        # ACK the SYN-ACK
        ack_seg = self._build_tcp_segment(dst_ip, src_port, dst_port, seq, srv_seq, ACK)
        self.send_ip(dst_ip, 6, ack_seg)

        # Send HTTP request
        payload = http_request.encode() if isinstance(http_request, str) else http_request
        psh_seg = self._build_tcp_segment(dst_ip, src_port, dst_port, seq, srv_seq, ACK | PSH, payload)
        self.send_ip(dst_ip, 6, psh_seg)
        seq += len(payload)

        # Receive response
        response_data = b''
        deadline = time.time() + timeout
        while time.time() < deadline:
            pkt = self.recv_ip(timeout=min(3, deadline - time.time()))
            if pkt is None:
                if response_data:
                    break
                continue

            ip_hdr_len = (pkt[0] & 0x0f) * 4
            ip_proto = pkt[9]
            if ip_proto != 6:
                continue

            tcp = pkt[ip_hdr_len:]
            if len(tcp) < 20:
                continue

            tcp_hdr_len = ((tcp[12] >> 4) & 0xf) * 4
            tcp_flags_val = struct.unpack('!H', tcp[12:14])[0] & 0x3f
            tcp_payload = tcp[tcp_hdr_len:]

            remote_seq = struct.unpack('!I', tcp[4:8])[0]

            if tcp_payload:
                response_data += tcp_payload
                # ACK the data
                srv_seq = remote_seq + len(tcp_payload)
                ack_seg = self._build_tcp_segment(dst_ip, src_port, dst_port, seq, srv_seq, ACK)
                self.send_ip(dst_ip, 6, ack_seg)

            if tcp_flags_val & FIN:
                srv_seq = remote_seq + len(tcp_payload) + 1
                fin_ack = self._build_tcp_segment(dst_ip, src_port, dst_port, seq, srv_seq, ACK | FIN)
                self.send_ip(dst_ip, 6, fin_ack)
                seq += 1
                break

        return response_data


if __name__ == '__main__':
    tunnel = IPOverWS('ws://127.0.0.1:18088/link?username=admin').connect()

    print('[*] Sending HTTP GET / to 10.0.0.8:80...')
    resp = tunnel.tcp_connect_and_send('10.0.0.8', 80,
        'GET / HTTP/1.1\r\nHost: 10.0.0.8\r\nConnection: close\r\n\r\n')

    if resp:
        print(f'[+] Response ({len(resp)} bytes):')
        print(resp.decode(errors='replace'))
    else:
        print('[-] No response')

    tunnel.close()
