"""Mail transport. Only non-secret account metadata lives in SQLite."""

import imaplib, ssl, smtplib, email, email.policy, subprocess, os, sqlite3, json
from email.message import EmailMessage
from pathlib import Path
from contextlib import contextmanager
from email.utils import getaddresses


@contextmanager
def db():
    root = Path.home() / ".local/state/quickintosh/organizer"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    con = sqlite3.connect(root / "mail.sqlite")
    con.row_factory = sqlite3.Row
    con.executescript("""CREATE TABLE IF NOT EXISTS accounts(address TEXT PRIMARY KEY, incoming TEXT, outgoing TEXT, oauth INTEGER);
 CREATE TABLE IF NOT EXISTS messages(address TEXT, folder TEXT, validity TEXT, uid TEXT, raw BLOB, PRIMARY KEY(address,folder,validity,uid));
 CREATE TABLE IF NOT EXISTS preferences(address TEXT PRIMARY KEY, signature TEXT, paused INTEGER);
 CREATE TABLE IF NOT EXISTS flags(address TEXT,folder TEXT,validity TEXT,uid TEXT,unread INTEGER,star INTEGER, PRIMARY KEY(address,folder,validity,uid));
 CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY,address TEXT,recipient TEXT,subject TEXT,body TEXT);
 CREATE TABLE IF NOT EXISTS categories(address TEXT,sender TEXT,category INTEGER,PRIMARY KEY(address,sender));""")
    try:
        with con:
            yield con
    finally:
        con.close()


def unread():
    with db() as con:
        return con.execute(
            "SELECT count(*) FROM flags JOIN messages USING(address,folder,validity,uid) JOIN accounts USING(address) WHERE folder='INBOX' AND unread=1 AND address NOT IN (SELECT address FROM preferences WHERE paused=1)"
        ).fetchone()[0]


def preferences(address):
    with db() as con:
        row = con.execute(
            "SELECT signature,paused FROM preferences WHERE address=?", (address,)
        ).fetchone()
        return tuple(row) if row else ("", False)


def accounts(active=False):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM accounts"
            + (
                " WHERE address NOT IN (SELECT address FROM preferences WHERE paused=1)"
                if active
                else ""
            )
        ).fetchall()


def secret(a, op="lookup", value=None):
    args = ["secret-tool", op]
    if op == "store":
        args += ["--label=Quickintosh Mail"]
    return subprocess.run(
        args + ["application", "org.quickintosh.Mail", "account", a],
        input=value,
        text=True,
        capture_output=True,
        check=True,
        timeout=60,
    ).stdout


SCOPES = ["https://mail.google.com/"]


def authorize(address):
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(
        os.environ["QUICKINTOSH_GOOGLE_OAUTH_FILE"], SCOPES
    )
    credentials = flow.run_local_server(port=0, timeout_seconds=180, login_hint=address)
    if not credentials.refresh_token:
        raise ValueError("Google")
    return credentials.to_json()


def auth(a):
    address = a["address"]
    data = secret(address)
    if not a["oauth"]:
        return data
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    cred = Credentials.from_authorized_user_info(json.loads(data), SCOPES)
    if not cred.valid:
        cred.refresh(Request())
        secret(address, "store", cred.to_json())
    return f"user={address}\x01auth=Bearer {cred.token}\x01\x01"


def server(value, port):
    host, sep, n = value.partition(":")
    return host, int(n) if sep else port


@contextmanager
def inbox(a, folder):
    password = auth(a)
    with imaplib.IMAP4_SSL(
        *server(a["incoming"], 993),
        ssl_context=ssl.create_default_context(),
        timeout=20,
    ) as client:
        if a["oauth"]:
            client.authenticate(
                "XOAUTH2", lambda challenge: b"" if challenge else password.encode()
            )
        else:
            client.login(a["address"], password)
        if folder.startswith("\\"):
            folder = special(client, folder)
        if client.select(folder)[0] != "OK":
            raise ValueError("folder")
        yield client, client.response("UIDVALIDITY")[1][0].decode()


def special(client, target):
    import re

    status, folders = client.list()
    if status == "OK":
        for line in folders:
            if isinstance(line, bytes):
                match = re.fullmatch(rb'\(([^)]*)\) (?:NIL|"[^"]*") (.+)', line)
                if match and target.encode() in match[1].lower().split():
                    return match[2]
    raise ValueError("SPECIAL-USE")


def refresh(a, folder):
    with inbox(a, folder) as (client, validity), db() as con:
        status, data = client.uid("search", None, "ALL")
        if status != "OK":
            raise ValueError("search")
        ids = [x.decode() for x in data[0].split()[-100:]]
        key = (a["address"], folder)
        # Replace flags only after both searches succeeded.
        states = []
        for query in ("UNSEEN", "FLAGGED"):
            status, data = client.uid("search", None, query)
            if status != "OK":
                raise ValueError("search")
            states.append(set(data[0].split()))
        con.execute("DELETE FROM flags WHERE address=? AND folder=?", key)
        con.executemany(
            "INSERT INTO flags VALUES(?,?,?,?,?,?)",
            [
                (
                    *key,
                    validity,
                    uid,
                    uid.encode() in states[0],
                    uid.encode() in states[1],
                )
                for uid in ids
            ],
        )
        for row in con.execute(
            "SELECT validity,uid FROM messages WHERE address=? AND folder=?", key
        ).fetchall():
            if row["validity"] != validity or row["uid"] not in ids:
                con.execute(
                    "DELETE FROM messages WHERE address=? AND folder=? AND validity=? AND uid=?",
                    (*key, *row),
                )
        con.commit()
        for uid in ids:
            item = (*key, validity, uid)
            if con.execute(
                "SELECT 1 FROM messages WHERE address=? AND folder=? AND validity=? AND uid=?",
                item,
            ).fetchone():
                continue
            status, data = client.uid("fetch", uid, "(BODY.PEEK[])")
            if status == "OK" and isinstance(data[0], tuple):
                con.execute(
                    "INSERT OR REPLACE INTO messages SELECT ?,?,?,?,? WHERE EXISTS (SELECT 1 FROM accounts WHERE address=? AND incoming=?)",
                    (*item, data[0][1], a["address"], a["incoming"]),
                )
                con.commit()


def flag(a, row, flag, enabled=True):
    with inbox(a, row["folder"]) as (client, validity):
        if (
            validity != row["validity"]
            or client.uid(
                "store",
                row["uid"],
                "+FLAGS.SILENT" if enabled else "-FLAGS.SILENT",
                flag,
            )[0]
            != "OK"
        ):
            raise ValueError("UID")
        field = "star" if flag == r"\Flagged" else "unread"
        with db() as con:
            con.execute(
                "UPDATE flags SET "
                + field
                + "=? WHERE address=? AND folder=? AND validity=? AND uid=?",
                (
                    enabled if field == "star" else not enabled,
                    *(row[k] for k in ("address", "folder", "validity", "uid")),
                ),
            )


def parse(raw):
    return email.message_from_bytes(raw, policy=email.policy.default)


def content(part):
    try:
        return part.get_content()
    except (LookupError, UnicodeError):
        return (part.get_payload(decode=True) or b"").decode("utf-8", "replace")


def category(message):
    text = str(message.get("Subject", "")).lower()
    if any(
        w in text
        for w in ("recibo", "purchase", "pedido", "invoice", "receipt", "pagamento")
    ):
        return 1
    if any(
        w in text for w in ("oferta", "desconto", "promo", "sale", "cupom")
    ) or message.get("List-Unsubscribe"):
        return 3
    if any(w in text for w in ("alert", "aviso", "update", "atualização", "security")):
        return 2
    return 0


def send(a, to, subject, plain, html, files, parent=None):
    msg = EmailMessage()
    msg["From"] = a["address"]
    msg["To"] = to
    msg["Subject"] = subject
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = email.utils.make_msgid()
    if parent and parent.get("Message-ID"):
        msg["In-Reply-To"] = str(parent["Message-ID"])
        msg["References"] = " ".join(
            str(parent.get("References", "")).split()[-20:]
            + [str(parent["Message-ID"])]
        )
    msg.set_content(plain)
    msg.add_alternative(html, subtype="html")
    for file in files:
        msg.add_attachment(
            Path(file).read_bytes(),
            maintype="application",
            subtype="octet-stream",
            filename=Path(file).name,
        )
    password = auth(a)
    host, port = server(a["outgoing"], 465)
    ctx = ssl.create_default_context()
    with (
        smtplib.SMTP(host, port, timeout=25)
        if port == 587
        else smtplib.SMTP_SSL(host, port, context=ctx, timeout=25)
    ) as client:
        if port == 587:
            client.starttls(context=ctx)
        if a["oauth"]:
            client.auth("XOAUTH2", lambda challenge=None: "" if challenge else password)
        else:
            client.login(a["address"], password)
        if client.send_message(msg, to_addrs=[x[1] for x in getaddresses([to])]):
            raise ValueError("recipient")


def move(account, row, destination):
    """Only use UID MOVE when supported. Never expunge unrelated messages."""
    with inbox(account, row["folder"]) as (client, validity):
        if validity != row["validity"] or "MOVE" not in client.capabilities:
            raise ValueError("MOVE")
        if client.uid("MOVE", row["uid"], special(client, destination))[0] != "OK":
            raise ValueError("MOVE")
        with db() as con:
            for table in ("messages", "flags"):
                con.execute(
                    "DELETE FROM "
                    + table
                    + " WHERE address=? AND folder=? AND validity=? AND uid=?",
                    tuple(row[x] for x in ("address", "folder", "validity", "uid")),
                )


def draft(address, recipient, subject, html, identifier):
    with db() as con:
        con.execute(
            "INSERT OR REPLACE INTO drafts VALUES(?,?,?,?,?)",
            (identifier, address, recipient, subject, html),
        )


def thread_key(address, msg, uid):
    references = str(
        msg.get("References") or msg.get("In-Reply-To") or msg.get("Message-ID") or uid
    ).split()
    return address, references[0] if references else uid
