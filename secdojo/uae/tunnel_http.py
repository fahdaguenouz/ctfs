#!/usr/bin/env python3
"""HTTP client through WebSocket IP tunnel for UAE CTF."""
import websocket, struct, random, time

class TunnelHTTP:
    def __init__(self, ws_url='ws://127.0.0.1:18088/link?username=admin', src_ip='10.0.0.1'):
        self.ws = websocket.create_connection(ws_url, timeout=15)
        self.ws.recv()  # welcome
        self.SRC = bytes(int(x) for x in src_ip.split('.'))
        self.DST = b'\x0a\x00\x00\x08'  # 10.0.0.8

    def _cksum(self, data):
        if len(data) % 2: data += b'\x00'
        s = 0
        for i in range(0, len(data), 2):
            s += (data[i] << 8) + data[i+1]
        s = (s >> 16) + (s & 0xffff)
        s += s >> 16
        return (~s) & 0xffff

    def _mk_tcp_pkt(self, sp, dp, seq, ack, flags, payload=b''):
        tcp = struct.pack('!HHIIHHHH', sp, dp, seq, ack, (5 << 12) | flags, 65535, 0, 0) + payload
        pseudo = struct.pack('!4s4sBBH', self.SRC, self.DST, 0, 6, len(tcp))
        ck = self._cksum(pseudo + tcp)
        tcp = struct.pack('!HHIIHHHH', sp, dp, seq, ack, (5 << 12) | flags, 65535, ck, 0) + payload
        total = 20 + len(tcp)
        ip_id = random.randint(0, 65535)
        ip = struct.pack('!BBHHHBBH4s4s', 0x45, 0, total, ip_id, 0x4000, 64, 6, 0, self.SRC, self.DST)
        ipck = self._cksum(ip)
        ip = struct.pack('!BBHHHBBH4s4s', 0x45, 0, total, ip_id, 0x4000, 64, 6, ipck, self.SRC, self.DST)
        return ip + tcp

    def http_request(self, method, path, headers='', body=b'', port=8080, username='admin'):
        sp = random.randint(40000, 60000)
        seq = random.randint(100000, 2000000000)

        # SYN
        self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, 0, 0x02))
        seq += 1

        self.ws.settimeout(5)
        try:
            op, pkt = self.ws.recv_data()
        except:
            return None
        if op != 2 or len(pkt) < 40:
            return None

        ihl = (pkt[0] & 0xf) * 4
        t = pkt[ihl:]
        fl = struct.unpack('!H', t[12:14])[0] & 0x3f
        if fl != 0x12:
            return None
        sseq = struct.unpack('!I', t[4:8])[0] + 1

        # ACK
        self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, sseq, 0x10))
        time.sleep(0.05)

        # Build HTTP request
        req = f'{method} {path} HTTP/1.1\r\nHost: 10.0.0.8:{port}\r\nX-Username: {username}\r\nConnection: close\r\n{headers}\r\n'
        if body:
            req_bytes = req.encode() + body
        else:
            req_bytes = req.encode()
        self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, sseq, 0x18, req_bytes))
        seq += len(req_bytes)

        # Collect response with fragmentation handling
        all_tcp_data = b''
        expecting = 0
        raw_buf = b''

        for _ in range(50):
            self.ws.settimeout(5)
            try:
                op, data = self.ws.recv_data()
            except:
                if all_tcp_data: break
                continue
            if op != 2: continue

            if len(data) >= 20 and (data[0] & 0xf0) == 0x40:
                ihl = (data[0] & 0xf) * 4
                total_len = struct.unpack('!H', data[2:4])[0]
                proto = data[9]

                if total_len > len(data):
                    expecting = total_len - len(data)
                    raw_buf = data
                    continue

                if proto == 6:
                    t = data[ihl:]
                    if len(t) < 20: continue
                    thl = ((t[12] >> 4) & 0xf) * 4
                    fl = struct.unpack('!H', t[12:14])[0] & 0x3f
                    rseq = struct.unpack('!I', t[4:8])[0]
                    pl = t[thl:]
                    if pl:
                        all_tcp_data += pl
                        sseq = rseq + len(pl)
                        self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, sseq, 0x10))
                    if fl & 0x01:
                        sseq = rseq + len(pl) + 1
                        self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, sseq, 0x11))
                        break
            else:
                if expecting > 0:
                    raw_buf += data
                    expecting -= len(data)
                    if expecting <= 0:
                        pkt_r = raw_buf
                        ihl = (pkt_r[0] & 0xf) * 4
                        proto = pkt_r[9]
                        if proto == 6:
                            t = pkt_r[ihl:]
                            thl = ((t[12] >> 4) & 0xf) * 4
                            fl = struct.unpack('!H', t[12:14])[0] & 0x3f
                            rseq = struct.unpack('!I', t[4:8])[0]
                            pl = t[thl:]
                            if pl:
                                all_tcp_data += pl
                                sseq = rseq + len(pl)
                                self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, sseq, 0x10))
                            if fl & 0x01:
                                sseq = rseq + len(pl) + 1
                                self.ws.send_binary(self._mk_tcp_pkt(sp, port, seq, sseq, 0x11))
                                break
                        raw_buf = b''
                else:
                    all_tcp_data += data

        return all_tcp_data

    def close(self):
        self.ws.close()


if __name__ == '__main__':
    t = TunnelHTTP()

    # Test various paths
    paths = ['/', '/admin', '/login', '/flag', '/dashboard', '/api', '/config',
             '/users', '/files', '/upload', '/download', '/shell', '/cmd',
             '/exec', '/run', '/console', '/terminal', '/ssh', '/ftp',
             '/robots.txt', '/.env', '/static', '/status', '/health']

    for path in paths:
        resp = t.http_request('GET', path)
        if resp:
            text = resp.decode(errors='replace')
            # Extract status line
            status = text.split('\r\n')[0] if '\r\n' in text else text[:50]
            body_start = text.find('\r\n\r\n')
            body = text[body_start+4:] if body_start >= 0 else ''
            if '404' not in status:
                print(f'{path:20s} → {status} | {body[:80]}')
        else:
            print(f'{path:20s} → No response (reconnecting...)')
            t.close()
            t = TunnelHTTP()

    t.close()
