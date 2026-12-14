"""Bounded, offline developer transformations; never evaluates pasted code."""
import base64
import hashlib
import json
import uuid
import html
import datetime
from urllib.parse import quote,unquote


def transform(text,operation):
    if not isinstance(text,str) or len(text)>1024*1024:raise ValueError('Input is limited to 1 MiB')
    if operation=='qr':return _qr_png(text)
    if operation=='base32':return base64.b32encode(text.encode()).decode()
    if operation=='unbase32':return base64.b32decode(text.strip(),casefold=True).decode()
    if operation=='base64url':return base64.urlsafe_b64encode(text.encode()).decode().rstrip('=')
    if operation=='unbase64url':
        value=text.strip()
        return base64.b64decode(value+'='*(-len(value)%4),altchars=b'-_',validate=True).decode()
    if operation=='jsonstring':return json.dumps(text,ensure_ascii=False)
    if operation=='unjsonstring':
        value=json.loads(text)
        if not isinstance(value,str):raise ValueError('Expected a JSON string')
        return value
    if operation=='sortjson':return json.dumps(json.loads(text),ensure_ascii=False,sort_keys=True,indent=2)
    if operation in ('sha3_256','sha3_512','blake2b','blake2s','sha384','sha224'):
        return hashlib.new(operation,text.encode()).hexdigest()
    if operation=='iso':
        stamp=datetime.datetime.fromisoformat(text.strip())
        if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=datetime.timezone.utc)
        return str(int(stamp.timestamp()))
    if operation=='lower':return text.lower()
    if operation=='upper':return text.upper()
    if operation=='trim':return '\n'.join(line.strip() for line in text.splitlines())
    if operation=='reverse':return '\n'.join(reversed(text.splitlines()))
    if operation=='html':return html.escape(text)
    if operation=='unhtml':return html.unescape(text)
    if operation=='hex':return text.encode().hex()
    if operation=='unhex':return bytes.fromhex(text).decode()
    if operation=='lines':return '\n'.join(sorted(text.splitlines()))
    if operation=='unique':return '\n'.join(dict.fromkeys(text.splitlines()))
    if operation=='count':return json.dumps(dict(characters=len(text),words=len(text.split()),lines=len(text.splitlines())),indent=2)
    if operation=='timestamp':
        value=float(text.strip())
        if abs(value)>100000000000:value/=1000
        return datetime.datetime.fromtimestamp(value,datetime.timezone.utc).isoformat()
    if operation=='json':return json.dumps(json.loads(text),ensure_ascii=False,indent=2)
    if operation=='minify':return json.dumps(json.loads(text),ensure_ascii=False,separators=(',',':'))
    if operation=='base64':return base64.b64encode(text.encode()).decode()
    if operation=='unbase64':return base64.b64decode(text.strip(),validate=True).decode()
    if operation=='url':return quote(text,safe='')
    if operation=='unurl':return unquote(text,errors='strict')
    if operation=='uuid':return str(uuid.uuid4())
    if operation=='sha256':return hashlib.sha256(text.encode()).hexdigest()
    if operation=='sha512':return hashlib.sha512(text.encode()).hexdigest()
    if operation=='jwt':
        parts=text.strip().split('.')
        if len(parts)!=3:raise ValueError('Enter a three-part JWT')
        def decode(value):return json.loads(base64.urlsafe_b64decode(value+'='*((4-len(value)%4)%4)))
        return json.dumps(dict(header=decode(parts[0]),payload=decode(parts[1]),signatureVerified=False),ensure_ascii=False,indent=2)
    raise ValueError('Unknown developer tool')


def _qr_png(text):
    """QR version 5-L, one Reed-Solomon block, mask 0, UTF-8 ECI."""
    import struct
    import zlib

    data = text.encode()
    if not 1 <= len(data) <= 105:
        raise ValueError('Enter 1 to 105 UTF-8 bytes for a QR code')
    # ECI 26, byte mode, byte count, payload and a terminator.
    bits = '0111000110100100' + format(len(data), '08b') + ''.join(format(b, '08b') for b in data)
    words = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)]
    if len(words) < 108:
        words.append(0)
    words.extend([236, 17] * 54)
    words = words[:108]

    def multiply(a, b):
        result = 0
        while b:
            if b & 1:
                result ^= a
            a = (a << 1) ^ (0x11d if a & 128 else 0)
            b >>= 1
        return result

    polynomial = [1]
    factor = 1
    for _ in range(26):
        polynomial.append(0)
        for i in range(len(polynomial)-1, 0, -1):
            polynomial[i] ^= multiply(polynomial[i-1], factor)
        factor = multiply(factor, 2)
    block = words + [0]*26
    for i in range(108):
        coefficient = block[i]
        for j, term in enumerate(polynomial):
            block[i+j] ^= multiply(coefficient, term)
    stream = iter(''.join(format(b, '08b') for b in words + block[-26:]))

    size = 37
    grid = [[None]*size for _ in range(size)]
    for i in range(size):
        grid[6][i] = grid[i][6] = i % 2 == 0
    for cx, cy in ((3, 3), (33, 3), (3, 33), (30, 30)):
        alignment = cx == cy == 30
        radius = 2 if alignment else 4
        for y in range(max(cy-radius, 0), min(cy+radius+1, size)):
            for x in range(max(cx-radius, 0), min(cx+radius+1, size)):
                distance = max(abs(x-cx), abs(y-cy))
                grid[y][x] = distance != 1 if alignment else distance not in (2, 4)

    first = [(8,y) for y in range(6)] + [(8,7),(8,8),(7,8)] + [(x,8) for x in reversed(range(6))]
    second = [(x,8) for x in range(36,28,-1)] + [(8,y) for y in range(30,37)]
    for locations in (first, second):
        for i, (x,y) in enumerate(locations):
            grid[y][x] = (0x77c4 >> i) & 1
    grid[29][8] = True
    for column in range(36, 0, -2):
        right = column if column > 6 else column-1
        for y in (range(36,-1,-1) if column % 4 == 0 else range(size)):
            for x in (right, right-1):
                if grid[y][x] is None:
                    grid[y][x] = int(next(stream, '0')) ^ int((x+y) % 2 == 0)

    def chunk(kind, payload):
        return struct.pack('>I',len(payload)) + kind + payload + struct.pack('>I',zlib.crc32(kind+payload))

    margin = [False]*4
    rows = [[False]*size]*4 + grid + [[False]*size]*4
    raw = b''.join((b'\0' + b''.join((b'\0' if cell else b'\xff')*6 for cell in margin+row+margin))*6 for row in rows)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',270,270,8,0,0,0,0))
    png += chunk(b'IDAT',zlib.compress(raw)) + chunk(b'IEND',b'')
    return 'data:image/png;base64,' + base64.b64encode(png).decode()
