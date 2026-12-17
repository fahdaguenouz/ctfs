import socket,json,sys
def agent(msg,wait=90):
    body=json.dumps({"message":msg})
    s=socket.socket(); s.settimeout(wait)
    s.connect(("10.8.0.100",80))
    req=(f"POST /api/agent HTTP/1.1\r\nHost: app.farce.dojo\r\nUser-Agent: curl/8\r\n"
         f"Accept: */*\r\nCookie: beemed_role=admin\r\nContent-Type: application/json\r\n"
         f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n{body}")
    s.sendall(req.encode()); data=b""
    while True:
        try:
            c=s.recv(4096)
            if not c: break
            data+=c
        except socket.timeout: break
    s.close()
    head,_,bd=data.partition(b"\r\n\r\n")
    # de-chunk if needed
    if b'chunked' in head.lower():
        out=b""; rest=bd
        while rest:
            ln,_,rest=rest.partition(b"\r\n")
            try: n=int(ln.strip(),16)
            except: break
            if n==0: break
            out+=rest[:n]; rest=rest[n+2:]
        bd=out
    return bd.decode(errors='replace')
if __name__=="__main__":
    print(agent(sys.argv[1]))
