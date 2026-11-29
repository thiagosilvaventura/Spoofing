"""
Mobile Finger Prints -Emulator.

Gera perfis SINTÉTICOS de smartphone e troca atributos por valores incompatíveis
("quimeras"). Cada atributo é validado por métricas reais (Levenshtein, Jaccard,
Hamming, cosseno, Haversine, limite físico de RTT, variância/entropia de sensores).

Dependências:  pip install streamlit pillow
Execute:       streamlit run QUIM_001.py   (ou o nome que você deu ao arquivo)

Os catálogos (modelos, GPUs, TTL, opções TCP...) são ILUSTRATIVOS: substitua por
medições do seu tráfego legítimo antes de calibrar regras reais.
"""
from __future__ import annotations

import hashlib
import io
import math
import random
import statistics
import zipfile
import json
from html import escape

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# --------------------------------------------------------------------------
# Matemática auxiliar
# --------------------------------------------------------------------------


def lev(a, b) -> int:
    """Distância de Levenshtein entre duas sequências (strings ou listas de tokens)."""
    a, b = list(a), list(b)
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if (a | b) else 1.0


def haversine(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def cosine(u, v) -> float:
    nu = math.sqrt(sum(x * x for x in u))
    nv = math.sqrt(sum(x * x for x in v))
    return sum(x * y for x, y in zip(u, v)) / (nu * nv)


def _h(*parts, n: int = 12) -> str:
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:n]


def _fmt(x) -> str:
    return f"{x:g}"


def _utc(minutes: int) -> str:
    return f"UTC{minutes / 60:+g}"


# --------------------------------------------------------------------------
# Catálogo ilustrativo de perfis coerentes
# --------------------------------------------------------------------------
CHROME = 130

ANDROID_FONTS = {"Roboto", "Noto Sans", "Droid Sans Mono", "Noto Serif", "Google Sans"}
IOS_FONTS = {"Helvetica Neue", "SF Pro", "Menlo", "Avenir", "Georgia"}
WIN_FONTS = {"Segoe UI", "Calibri", "Consolas", "Arial", "Cambria"}

TCP_OPTS = {
    "linux": ["MSS", "SACK", "TS", "NOP", "WS"],
    "apple": ["MSS", "NOP", "WS", "NOP", "NOP", "TS", "SACK", "EOL"],
    "windows": ["MSS", "NOP", "WS", "NOP", "NOP", "SACK"],
}

EXT_POOL = [
    "ANGLE_instanced_arrays", "EXT_blend_minmax", "EXT_color_buffer_half_float",
    "EXT_float_blend", "EXT_frag_depth", "EXT_shader_texture_lod",
    "EXT_sRGB", "EXT_texture_compression_bptc", "EXT_texture_compression_rgtc",
    "EXT_texture_filter_anisotropic", "OES_element_index_uint", "OES_fbo_render_mipmap",
    "OES_standard_derivatives", "OES_texture_float", "OES_texture_float_linear",
    "OES_texture_half_float", "OES_texture_half_float_linear", "OES_vertex_array_object",
    "WEBGL_color_buffer_float", "WEBGL_compressed_texture_astc", "WEBGL_compressed_texture_etc",
    "WEBGL_compressed_texture_s3tc", "WEBGL_compressed_texture_pvrtc", "WEBGL_debug_renderer_info",
    "WEBGL_debug_shaders", "WEBGL_depth_texture", "WEBGL_draw_buffers",
    "WEBGL_lose_context", "WEBGL_multi_draw", "KHR_parallel_shader_compile",
]


def _android(name, model, ver, api, css, dpr, cores, mem, gpu, vendor, max_tex, kernel):
    return dict(
        name=name, model=model, family="android", fam_label="Android",
        os_ver=f"Android {ver}", api=api, browser=f"Chrome {CHROME}", bver=float(CHROME),
        feat=(CHROME - 1, CHROME + 1),
        ua=(f"Mozilla/5.0 (Linux; Android {ver}; {model}) AppleWebKit/537.36 "
            f"(KHTML, like Gecko) Chrome/{CHROME}.0.0.0 Mobile Safari/537.36"),
        ch_ua=(f'"Chromium";v="{CHROME}", "Google Chrome";v="{CHROME}", "Not?A_Brand";v="99"; '
               f'platform="Android"; mobile=?1'),
        nav_platform="Linux armv81", tls="chromium/boringssl", h2=["m", "a", "s", "p"],
        css=css, dpr=dpr, cores=str(cores), mem=str(mem), touch="5",
        gpu=gpu, vendor=vendor, max_tex=str(max_tex),
        kernel=f"Linux {kernel} (Android)", ttl=64, tcp=TCP_OPTS["linux"],
        fonts=ANDROID_FONTS, webview=f"Chrome WebView {CHROME} · API {api}",
    )


def _ios(name, model, ver, css, dpr, cores, max_tex):
    major = ver.replace("_", ".")
    return dict(
        name=name, model=model, family="ios", fam_label="iOS",
        os_ver=f"iOS {major}", api=0, browser=f"Safari {major}", bver=float(major),
        feat=(17.0, 17.6),
        ua=(f"Mozilla/5.0 (iPhone; CPU iPhone OS {ver} like Mac OS X) AppleWebKit/605.1.15 "
            f"(KHTML, like Gecko) Version/{major} Mobile/15E148 Safari/604.1"),
        ch_ua="not sent (Safari)", nav_platform="iPhone", tls="safari/apple-tls",
        h2=["m", "s", "p", "a"], css=css, dpr=dpr, cores=str(cores), mem="n/a", touch="5",
        gpu="Apple GPU", vendor="Apple Inc.", max_tex=str(max_tex),
        kernel="XNU 23 (Darwin, iOS)", ttl=64, tcp=TCP_OPTS["apple"],
        fonts=IOS_FONTS, webview="WKWebView (WebKit 605.1.15)",
    )


PROFILES = [
    _android("Galaxy S23", "SM-S911B", 14, 34, (360, 780), 3.0, 8, 8,
             "ANGLE (Qualcomm, Adreno (TM) 740, OpenGL ES 3.2)", "Google Inc. (Qualcomm)", 16384, "5.15"),
    _android("Pixel 8", "Pixel 8", 14, 34, (412, 915), 2.625, 8, 8,
             "ANGLE (ARM, Mali-G715-Immortalis MC10, OpenGL ES 3.2)", "Google Inc. (ARM)", 8192, "6.1"),
    _android("Redmi Note 12", "23021RAA2Y", 13, 33, (393, 873), 2.75, 8, 4,
             "ANGLE (Qualcomm, Adreno (TM) 619, OpenGL ES 3.2)", "Google Inc. (Qualcomm)", 8192, "5.10"),
    _android("Galaxy A54", "SM-A546E", 14, 34, (384, 832), 2.8125, 8, 4,
             "ANGLE (ARM, Mali-G68, OpenGL ES 3.2)", "Google Inc. (ARM)", 8192, "5.15"),
    _ios("iPhone 15", "iPhone15,4", "17_5", (393, 852), 3.0, 6, 16384),
    _ios("iPhone 13", "iPhone14,5", "17_5", (390, 844), 3.0, 6, 16384),
]

CATALOG_MODELS = {p["model"] for p in PROFILES}
CATALOG_GPUS = {p["gpu"] for p in PROFILES}

DESKTOP_GPUS = [
    "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)",
    "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)",
    "ANGLE (AMD, AMD Radeon RX 6600 Direct3D11 vs_5_0 ps_5_0, D3D11)",
]
SOFT_GPUS = [
    "ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)",
    "llvmpipe (LLVM 15.0.7, 256 bits)",
    "Mesa Software Rasterizer",
]

LOCS = [
    dict(cc="BR", tz="America/Sao_Paulo", dst=(-180, -180), lang="pt-BR", langs="pt-BR, pt, en-US, en", lat=-15.8, lon=-47.9),
    dict(cc="PT", tz="Europe/Lisbon", dst=(0, 60), lang="pt-PT", langs="pt-PT, pt, en", lat=38.7, lon=-9.1),
    dict(cc="DE", tz="Europe/Berlin", dst=(60, 120), lang="de-DE", langs="de-DE, de, en", lat=52.5, lon=13.4),
    dict(cc="GR", tz="Europe/Athens", dst=(120, 180), lang="el-GR", langs="el-GR, el, en", lat=38.0, lon=23.7),
    dict(cc="MX", tz="America/Mexico_City", dst=(-360, -360), lang="es-MX", langs="es-MX, es, en", lat=19.4, lon=-99.1),
]
BAD_LOCS = [
    dict(cc="CN", tz="Asia/Shanghai", dst=(480, 480), lang="zh-CN", langs="zh-CN, zh", lat=39.9, lon=116.4),
    dict(cc="VN", tz="Asia/Ho_Chi_Minh", dst=(420, 420), lang="vi-VN", langs="vi-VN, vi", lat=21.0, lon=105.8),
    dict(cc="IN", tz="Asia/Kolkata", dst=(330, 330), lang="en-IN", langs="en-IN, hi", lat=28.6, lon=77.2),
    dict(cc="RU", tz="Europe/Moscow", dst=(180, 180), lang="ru-RU", langs="ru-RU, ru", lat=55.8, lon=37.6),
    dict(cc="NG", tz="Africa/Lagos", dst=(60, 60), lang="en-NG", langs="en-NG, en", lat=9.1, lon=7.4),
]

WIN_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")
HEADLESS_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) HeadlessChrome/130.0.0.0 Safari/537.36")

# --------------------------------------------------------------------------
# Categorias e atributos
# --------------------------------------------------------------------------
CATS = {
    "browser": ("Browser", "Navegador", "🌐"),
    "hardware": ("Hardware", "Hardware", "🔧"),
    "graphics": ("Graphics / WebGL", "Gráficos / WebGL", "🎨"),
    "kernel": ("Kernel / Network stack", "Kernel / Pilha de rede", "🧬"),
    "sensors": ("Sensors", "Sensores", "📡"),
    "software": ("Software / Automation", "Software / Automação", "🧩"),
    "locale": ("Locale / Geo-network", "Locale / Geo-rede", "🌍"),
}

ATTRS: list[dict] = []


def reg(key, cat, en, pt, rule, fn):
    ATTRS.append(dict(key=key, cat=cat, en=en, pt=pt, rule=rule, fn=fn))


def pick(rng, seq):
    return seq[rng.randrange(len(seq))]


def simple(field, bad_pool, fmt=lambda v: v):
    """Atributo categórico: coerente = valor do perfil; quimera = valor de um pool incompatível."""
    def fn(c, rng, chim):
        good = fmt(c["p"][field])
        if not chim:
            return good, True
        v = pick(rng, [b for b in bad_pool if b != good])
        return v, v == good
    return fn


def seq_attr(field, bad_seqs):
    """Sequência de tokens comparada por Levenshtein (ordem de pseudo-headers, opções TCP...)."""
    def fn(c, rng, chim):
        good = c["p"][field]
        seq = good if not chim else pick(rng, [s for s in bad_seqs if s != good])
        d = lev(seq, good)
        return f"{','.join(seq)}  (d={d})", d == 0
    return fn


def mutate(s, rng):
    idx = [i for i, ch in enumerate(s) if ch.isdigit()] or [i for i, ch in enumerate(s) if ch.isalpha()]
    i = pick(rng, idx)
    pool = "0123456789" if s[i].isdigit() else "abcdefghijklmnopqrstuvwxyz"
    return s[:i] + pick(rng, [x for x in pool if x != s[i].lower()]) + s[i + 1:]


# ---- Browser -------------------------------------------------------------
reg("ua", "browser", "User-Agent", "User-Agent", "UserAgentClientHintsConsistencyDistance",
    simple("ua", [WIN_UA, HEADLESS_UA, "python-requests/2.31.0", "Go-http-client/2.0"]))
reg("ch_ua", "browser", "Client Hints (Sec-CH-UA)", "Client Hints (Sec-CH-UA)", "UserAgentClientHintsConsistencyDistance",
    simple("ch_ua", ['"Chromium";v="118", "Google Chrome";v="118"; platform="Windows"; mobile=?0',
                     '"HeadlessChrome";v="130"; platform="Linux"; mobile=?0']))
reg("nav_platform", "browser", "navigator.platform", "navigator.platform", "UserAgentClientHintsConsistencyDistance",
    simple("nav_platform", ["Win32", "Linux x86_64", "MacIntel"]))
reg("tls", "browser", "TLS client family", "Família do cliente TLS", "TlsHttp2SequenceEditDistanceMismatch",
    simple("tls", ["go-crypto/tls", "python-urllib3/openssl", "curl/openssl"]))
reg("h2", "browser", "HTTP/2 pseudo-header order", "Ordem de pseudo-headers HTTP/2", "TlsHttp2SequenceEditDistanceMismatch",
    seq_attr("h2", [["a", "m", "p", "s"], ["m", "p", "a", "s"], ["m", "a", "s", "p"], ["m", "s", "p", "a"]]))


def f_feat(c, rng, chim):
    p = c["p"]
    lo, hi = p["feat"]
    if chim:
        shift = 34 if p["family"] == "android" else 2.5
        lo, hi = lo - shift, hi - shift
    ok = lo <= p["bver"] <= hi
    return f"declared {_fmt(p['bver'])} · features ⇒ v∈[{_fmt(lo)}, {_fmt(hi)}]", ok


reg("feat", "browser", "Browser version vs. features", "Versão do navegador vs. features",
    "BrowserVersionFeatureEnvelopeMismatch", f_feat)

# ---- Hardware ------------------------------------------------------------


def f_model(c, rng, chim):
    good = c["p"]["model"]
    if not chim:
        return f"{good}  (d=0)", True
    for _ in range(20):
        v = mutate(good, rng) if rng.random() < 0.7 else "sdk_gphone64_x86_64"
        if v not in CATALOG_MODELS:
            break
    d = min(lev(v, m) for m in CATALOG_MODELS)
    return f"{v}  (d={d} to catalog)", v == good


reg("model", "hardware", "Device model", "Modelo do aparelho", "AndroidModelBuildCatalogMismatch", f_model)
reg("cores", "hardware", "hardwareConcurrency", "hardwareConcurrency", "DeviceHardwareJointPlausibilityScore",
    simple("cores", ["32", "64", "16", "1"]))
reg("mem", "hardware", "deviceMemory (GB)", "deviceMemory (GB)", "DeviceHardwareJointPlausibilityScore",
    simple("mem", ["32", "16", "0.25"]))
reg("touch", "hardware", "maxTouchPoints", "maxTouchPoints", "DeviceHardwareJointPlausibilityScore",
    simple("touch", ["0", "1"]))


def f_screen(c, rng, chim):
    p = c["p"]
    w, h = p["css"]
    dpr = p["dpr"]
    if chim:
        w, h, dpr = pick(rng, [(1920, 1080, 1.0), (w, h, 1.0), (412, 915, 3.0), (1366, 768, 1.0)])
    ok = (w, h) == p["css"] and dpr == p["dpr"]
    return f"{w}×{h} @ DPR {_fmt(dpr)}", ok


reg("screen", "hardware", "Screen & DPR", "Tela e DPR", "ScreenViewportDprCatalogDistance", f_screen)


def f_viewport(c, rng, chim):
    sw, sh = c["p"]["css"]
    if not chim:
        iw, ih = sw, sh - rng.randint(56, 120)
    else:
        iw, ih = pick(rng, [(1280, 720), (800, 600), (sw + 140, sh)])
    ok = iw == sw and ih <= sh
    return f"inner {iw}×{ih} / screen {sw}×{sh}", ok


reg("viewport", "hardware", "Viewport vs. screen", "Viewport vs. tela", "ScreenViewportDprCatalogDistance", f_viewport)

# ---- Graphics ------------------------------------------------------------


def f_renderer(c, rng, chim):
    good = c["p"]["gpu"]
    if not chim:
        return f"{good}  (d=0)", True
    mode = pick(rng, ["near", "desktop", "software"])
    v = mutate(good, rng) if mode == "near" else pick(rng, DESKTOP_GPUS if mode == "desktop" else SOFT_GPUS)
    d = min(lev(v, g) for g in CATALOG_GPUS)
    return f"{v}  (d={d})", v == good


reg("renderer", "graphics", "UNMASKED_RENDERER_WEBGL", "UNMASKED_RENDERER_WEBGL", "GpuRendererCatalogNearMissLevenshtein", f_renderer)
reg("vendor", "graphics", "UNMASKED_VENDOR_WEBGL", "UNMASKED_VENDOR_WEBGL", "GpuRendererCatalogNearMissLevenshtein",
    simple("vendor", ["Google Inc. (NVIDIA)", "Google Inc. (Google)", "Mesa/X.org", "Intel Inc."]))


def ext_set(gpu):
    return set(random.Random(gpu).sample(EXT_POOL, 22))


def f_ext(c, rng, chim):
    good = ext_set(c["p"]["gpu"])
    s = good if not chim else ext_set(pick(rng, DESKTOP_GPUS + SOFT_GPUS))
    j = jaccard(s, good)
    return f"#{_h(sorted(s), n=8)} · {len(s)} ext · J={j:.2f}", j >= 0.9


reg("ext", "graphics", "WebGL extensions (hash/Jaccard)", "Extensões WebGL (hash/Jaccard)", "WebGlExtensionParameterJaccardMismatch", f_ext)
reg("max_tex", "graphics", "MAX_TEXTURE_SIZE", "MAX_TEXTURE_SIZE", "WebGlExtensionParameterJaccardMismatch",
    simple("max_tex", ["32768", "4096", "2048"]))


def f_canvas(c, rng, chim):
    base = int(_h("canvas", c["p"]["model"], n=16), 16)
    flips = rng.randint(1, 4) if chim else 0
    noisy = base
    for b in rng.sample(range(64), flips):
        noisy ^= 1 << b
    d = bin(base ^ noisy).count("1")
    return f"{noisy:016x} · Δ{d} bit/reload", d == 0


def f_audio(c, rng, chim):
    base = [random.Random(c["p"]["model"] + str(i)).uniform(-1, 1) for i in range(16)]
    vec = [x + rng.gauss(0, 0.02) for x in base] if chim else base
    cs = cosine(base, vec)
    return f"#{_h('audio', *[round(x, 4) for x in vec], n=8)} · cos={cs:.5f}", cs > 0.999999


reg("canvas", "graphics", "Canvas hash (stability)", "Hash de Canvas (estabilidade)", "CanvasHashHammingNearDuplicateInXOrMoreAccounts", f_canvas)
reg("audio", "graphics", "Audio fingerprint (stability)", "Fingerprint de áudio (estabilidade)", "AudioFingerprintCosineNearDuplicateInXOrMoreAccounts", f_audio)

# ---- Kernel / pilha de rede ---------------------------------------------
reg("os_ver", "kernel", "OS version", "Versão do SO", "TcpIpOptionsMahalanobisOsMismatch",
    simple("os_ver", ["Windows NT 10.0", "Linux x86_64 (Ubuntu 22.04)", "macOS 14.4"]))
reg("kernel", "kernel", "Kernel (inferred)", "Kernel (inferido)", "TcpIpOptionsMahalanobisOsMismatch",
    simple("kernel", ["NT 10.0.19045", "Linux 6.5 x86_64 (Debian)", "Darwin 23 x86_64 (macOS)"]))


def f_ttl(c, rng, chim):
    init = pick(rng, [128, 255]) if chim else c["p"]["ttl"]
    hops = rng.randint(6, 18)
    return f"observed {init - hops} → initial {init} (≈{hops} hops)", init == c["p"]["ttl"]


reg("ttl", "kernel", "TCP initial TTL", "TTL inicial TCP", "TcpIpOptionsMahalanobisOsMismatch", f_ttl)
reg("tcp", "kernel", "TCP options order", "Ordem das opções TCP", "TcpIpOptionsMahalanobisOsMismatch",
    seq_attr("tcp", [TCP_OPTS["linux"], TCP_OPTS["apple"], TCP_OPTS["windows"]]))

# ---- Sensores ------------------------------------------------------------
G = 9.81


def _stats3(samples):
    n = len(samples)
    mean = [sum(s[i] for s in samples) / n for i in range(3)]
    mags = [math.sqrt(sum(v * v for v in s)) for s in samples]
    return mean, sum(mags) / n, statistics.pstdev(mags)


def f_accel(c, rng, chim):
    if not chim:
        x0, z0 = rng.uniform(-1.5, 1.5), rng.uniform(0.5, 3.0)
        y0 = math.sqrt(max(G * G - x0 * x0 - z0 * z0, 0))
        s = [(x0 + rng.gauss(0, .03), y0 + rng.gauss(0, .03), z0 + rng.gauss(0, .03)) for _ in range(30)]
    else:
        base = pick(rng, [(0.0, 0.0, 0.0), (0.0, 0.0, G)])
        s = [base] * 30
    mean, mag, sd = _stats3(s)
    ok = abs(mag - G) < 0.4 and sd > 0.005
    return f"x={mean[0]:+.2f} y={mean[1]:+.2f} z={mean[2]:+.2f} |g|={mag:.2f} σ={sd:.3f}", ok


def f_gyro(c, rng, chim):
    if not chim:
        s = [(rng.gauss(0, .01), rng.gauss(0, .01), rng.gauss(0, .01)) for _ in range(30)]
    else:
        s = [(0.0, 0.0, 0.0)] * 30
    mean, _, _ = _stats3(s)
    sd = statistics.pstdev([v for t in s for v in t])
    return f"x={mean[0]:+.4f} y={mean[1]:+.4f} z={mean[2]:+.4f} rad/s σ={sd:.4f}", sd > 0.0003


def f_mag(c, rng, chim):
    if not chim:
        b0 = rng.uniform(28, 60)
        s = [(b0 * .6 + rng.gauss(0, .3), b0 * .5 + rng.gauss(0, .3), b0 * .62 + rng.gauss(0, .3)) for _ in range(30)]
    else:
        s = [pick(rng, [(0.0, 0.0, 0.0), (180.0, 180.0, 180.0)])] * 30
    _, mag, sd = _stats3(s)
    return f"|B|={mag:.1f} µT σ={sd:.2f}", 20 <= mag <= 70 and sd > 0.01


def f_batt(c, rng, chim):
    if chim:
        return "100% · AC charging · identical across 5 sessions", False
    lvl = rng.randint(18, 96)
    return f"{lvl}% · discharging · varies across sessions", True


reg("accel", "sensors", "Accelerometer", "Acelerômetro", "SensorBatteryPhysicalPlausibilityEntropy", f_accel)
reg("gyro", "sensors", "Gyroscope", "Giroscópio", "SensorBatteryPhysicalPlausibilityEntropy", f_gyro)
reg("mag", "sensors", "Magnetometer", "Magnetômetro", "SensorBatteryPhysicalPlausibilityEntropy", f_mag)
reg("batt", "sensors", "Battery", "Bateria", "SensorBatteryPhysicalPlausibilityEntropy", f_batt)

# ---- Software / automação ------------------------------------------------


def f_webdriver(c, rng, chim):
    if not chim:
        return "navigator.webdriver=false · no headless markers", True
    return pick(rng, ["navigator.webdriver=true", "HeadlessChrome token in UA", "window.cdc_ automation property found"]), False


def f_fonts(c, rng, chim):
    p = c["p"]
    if not chim:
        fonts = set(p["fonts"]) | ({"Open Sans"} if rng.random() < .5 else set())
    else:
        fonts = set(WIN_FONTS) | {pick(rng, sorted(p["fonts"]))}
    j = jaccard(fonts, p["fonts"])
    return f"{', '.join(sorted(fonts)[:3])}… · J={j:.2f} vs {p['fam_label']}", j >= 0.5


def f_build(c, rng, chim):
    p = c["p"]
    if p["family"] == "android":
        if not chim:
            return f"ro.product.model={p['model']} · ro.kernel.qemu=0", True
        return pick(rng, ["ro.product.model=sdk_gphone64_x86_64 · ro.kernel.qemu=1",
                          "ro.hardware=ranchu · ro.kernel.qemu=1"]), False
    if not chim:
        return f"hw.machine={p['model']}", True
    return "hw.machine=x86_64 (Simulator)", False


def f_webview(c, rng, chim):
    p = c["p"]
    if p["family"] == "android":
        if not chim:
            return p["webview"], True
        api = pick(rng, [21, 22])
        return f"Chrome WebView {CHROME} · API {api} (below min. supported)", api >= 26
    if not chim:
        return p["webview"], True
    return f"Blink engine {CHROME} (UA claims Safari)", False


reg("webdriver", "software", "WebDriver / headless markers", "WebDriver / marcas headless", "BrowserVersionFeatureEnvelopeMismatch", f_webdriver)
reg("fonts", "software", "Installed fonts", "Fontes instaladas", "FontSetOsJaccardCompatibility", f_fonts)
reg("build", "software", "Build properties / emulator", "Propriedades de build / emulador", "AndroidModelBuildCatalogMismatch", f_build)
reg("webview", "software", "WebView / engine", "WebView / engine", "BrowserVersionFeatureEnvelopeMismatch", f_webview)

# ---- Locale / geo-rede ---------------------------------------------------


def f_tz(c, rng, chim):
    loc = c["loc"]
    if not chim:
        tz, dst = loc["tz"], loc["dst"]
    else:
        modes = ["far"] + (["nodst"] if loc["dst"][0] != loc["dst"][1] else [])
        if pick(rng, modes) == "far":
            b = pick(rng, BAD_LOCS)
            tz, dst = b["tz"], b["dst"]
        else:
            tz, dst = loc["tz"], (loc["dst"][0], loc["dst"][0])
    return f"{tz} · Jan {_utc(dst[0])} / Jul {_utc(dst[1])}", tz == loc["tz"] and dst == loc["dst"]


def f_lang(c, rng, chim):
    loc = c["loc"]
    langs = pick(rng, BAD_LOCS)["langs"] if chim else loc["langs"]
    return langs, langs.split(",")[0].strip() == loc["lang"]


def f_ip(c, rng, chim):
    loc = c["loc"]
    cc = pick(rng, BAD_LOCS)["cc"] if chim else loc["cc"]
    return (f"{cc} ≠ {loc['cc']} (tz/locale)" if chim else f"{cc} · matches tz/locale"), cc == loc["cc"]


def f_webrtc(c, rng, chim):
    loc = c["loc"]
    if chim:
        b = pick(rng, BAD_LOCS)
        d = haversine(loc["lat"], loc["lon"], b["lat"], b["lon"])
        cc = b["cc"]
    else:
        d, cc = rng.uniform(0, 40), loc["cc"]
    return f"ICE public IP geo {cc} · Δ{d:,.0f} km vs HTTP IP", d <= 150


def f_rtt(c, rng, chim):
    if chim:
        d = rng.uniform(6000, 12000)
        rtt = rng.uniform(3, 9)
    else:
        d = rng.uniform(150, 1800)
        rtt = d / 100 * rng.uniform(1.4, 2.4) + rng.uniform(8, 25)
    rmin = d / 100  # ida e volta a ~200 km/ms na fibra
    return f"geo→PoP {d:,.0f} km · RTT {rtt:.0f} ms (min {rmin:.0f} ms)", rtt >= rmin


def f_asn(c, rng, chim):
    if not chim:
        return "Mobile carrier / residential ISP", True
    return pick(rng, ["Datacenter / hosting ASN", "Public VPN / proxy range"]), False


reg("tz", "locale", "Timezone & DST", "Timezone e DST", "TimezoneDstLocaleGeoConsistency", f_tz)
reg("lang", "locale", "Accept-Language", "Accept-Language", "TimezoneDstLocaleGeoConsistency", f_lang)
reg("ip", "locale", "IP country", "País do IP", "TimezoneDstLocaleGeoConsistency", f_ip)
reg("webrtc", "locale", "WebRTC IP vs. HTTP IP", "IP WebRTC vs. IP HTTP", "WebRtcIpGeoMismatch", f_webrtc)
reg("rtt", "locale", "RTT vs. speed of light", "RTT vs. velocidade da luz", "NetworkRttSpeedOfLightFeasibility", f_rtt)
reg("asn", "locale", "ASN class", "Classe do ASN", "WebRtcIpGeoMismatch", f_asn)

ATTR = {a["key"]: a for a in ATTRS}
ALL_KEYS = [a["key"] for a in ATTRS]
DEFAULT_ON = {"ua", "model", "screen", "renderer", "accel", "ttl", "tz"}


def label(key: str, lang: str) -> str:
    return ATTR[key]["pt" if lang == "pt" else "en"]


def cat_name(cat: str, lang: str) -> str:
    en, pt, icon = CATS[cat]
    return f"{icon} {pt if lang == 'pt' else en}"


# --------------------------------------------------------------------------
# "Por quês": explicação em linguagem simples para cada quimera
# --------------------------------------------------------------------------
WHY = {
    "ua": ("O User-Agent anuncia um aparelho que não é este celular (PC Windows, script ou navegador sem tela). Bots trocam esse texto com facilidade.",
           "The User-Agent announces a device that is not this phone (Windows PC, script or headless browser). Bots swap this text easily."),
    "ch_ua": ("Os Client Hints dizem uma versão/plataforma diferente da do User-Agent. Quem edita só um dos dois denuncia a troca.",
              "Client Hints report a different version/platform than the User-Agent. Editing only one of them gives the swap away."),
    "nav_platform": ("A plataforma informada pelo navegador não é a de um celular (ex.: Win32). O sistema real parece ser outro.",
                     "The platform reported by the browser is not a phone's (e.g. Win32). The real system looks different."),
    "tls": ("A 'assinatura' da conexão segura (TLS) é de uma biblioteca de scripts (Go, Python, curl) e não do navegador do celular.",
            "The secure-connection (TLS) 'signature' belongs to a scripting library (Go, Python, curl), not to the phone's browser."),
    "h2": ("A ordem dos cabeçalhos HTTP/2 é diferente da do navegador declarado (d > 0). Cada cliente tem a sua ordem típica.",
           "The HTTP/2 header order differs from the declared browser's (d > 0). Each client has its own typical order."),
    "feat": ("As funções que o navegador realmente suporta indicam uma versão muito diferente da declarada: o motor real é outro.",
             "The features the browser really supports point to a very different version than declared: the real engine is another one."),
    "model": ("Este modelo não existe no catálogo (ou difere em poucos caracteres de um real): perfil montado à mão ou emulador.",
              "This model is not in the catalog (or is a few characters away from a real one): hand-built profile or emulator."),
    "cores": ("Número de núcleos incomum para este modelo de celular.",
              "Unusual number of CPU cores for this phone model."),
    "mem": ("Memória impossível para este aparelho (o navegador informa no máximo 8 GB e valores em potência de 2).",
            "Impossible memory for this device (browsers report at most 8 GB, in powers of 2)."),
    "touch": ("Celular real aceita vários toques ao mesmo tempo. 0 ou 1 aponta para PC ou emulador sem tela sensível.",
              "A real phone accepts several simultaneous touches. 0 or 1 points to a PC or an emulator without a touchscreen."),
    "screen": ("Resolução/DPR que não existem neste modelo (ex.: tela de PC, ou DPR 1 num celular de alta densidade).",
               "Resolution/DPR that do not exist on this model (e.g. a PC screen, or DPR 1 on a high-density phone)."),
    "viewport": ("A área visível do navegador é diferente da tela do celular: típico de janela de PC ou navegador headless redimensionado.",
                 "The browser's visible area differs from the phone screen: typical of a PC window or a resized headless browser."),
    "renderer": ("A placa de vídeo informada não é a deste celular (GPU de PC, renderizador por software ou texto com erro de poucos caracteres).",
                 "The reported graphics card is not this phone's (PC GPU, software renderer, or text a few characters off)."),
    "vendor": ("O fabricante da GPU não combina com o chip do celular.",
               "The GPU vendor does not match the phone's chip."),
    "ext": ("As extensões WebGL suportadas (Jaccard baixo) são as de outra GPU: o texto da placa foi trocado, o hardware real não.",
            "The supported WebGL extensions (low Jaccard) belong to another GPU: the card name was swapped, the real hardware was not."),
    "max_tex": ("Limite de textura incompatível com a GPU declarada.",
                "Texture limit incompatible with the declared GPU."),
    "canvas": ("O hash do Canvas muda alguns bits a cada recarga: ruído injetado por navegador antidetect. Aparelho real é estável.",
               "The Canvas hash changes a few bits on every reload: noise injected by an antidetect browser. A real device is stable."),
    "audio": ("O fingerprint de áudio varia um pouco a cada leitura (cosseno < 1): ruído artificial. Hardware real repete exatamente.",
              "The audio fingerprint varies slightly on every read (cosine < 1): artificial noise. Real hardware repeats exactly."),
    "os_ver": ("O sistema operacional inferido pela rede é outro (ex.: Windows num suposto Android/iOS).",
               "The operating system inferred from the network is different (e.g. Windows on a supposed Android/iOS)."),
    "kernel": ("O kernel inferido não é o de um celular Android/iOS.",
               "The inferred kernel is not an Android/iOS phone's."),
    "ttl": ("O TTL inicial dos pacotes (128/255) é de Windows e equipamentos de rede. Celulares Android/iOS usam 64: o aparelho real é provavelmente um PC.",
            "The packets' initial TTL (128/255) is typical of Windows and network gear. Android/iOS phones use 64: the real device is probably a PC."),
    "tcp": ("A ordem das opções TCP é de outro sistema (d > 0): a pilha de rede real não é a do celular declarado.",
            "The TCP option order belongs to another system (d > 0): the real network stack is not the declared phone's."),
    "accel": ("Acelerômetro zerado ou perfeitamente constante. Celular real sempre oscila um pouco e sente a gravidade (~9,81 m/s²).",
              "Accelerometer at zero or perfectly constant. A real phone always wobbles a little and feels gravity (~9.81 m/s²)."),
    "gyro": ("Giroscópio parado em zero absoluto. Aparelho real tem micro-ruído.",
             "Gyroscope frozen at absolute zero. A real device has micro-noise."),
    "mag": ("Magnetômetro zerado ou saturado. O campo magnético da Terra (20–70 µT) sempre aparece num celular real.",
            "Magnetometer at zero or saturated. Earth's magnetic field (20–70 µT) always shows up on a real phone."),
    "batt": ("Bateria sempre em 100% e carregando, igual em todas as sessões: configuração padrão de emulador.",
             "Battery always at 100% and charging, identical in every session: default emulator setup."),
    "webdriver": ("Há marcas de automação no navegador (webdriver, Headless, propriedades do Selenium).",
                  "There are automation markers in the browser (webdriver, Headless, Selenium properties)."),
    "fonts": ("As fontes instaladas são de Windows, não do sistema do celular (Jaccard baixo): perfil copiado de outro computador.",
              "The installed fonts are Windows fonts, not the phone's system (low Jaccard): profile copied from another computer."),
    "build": ("As propriedades de build indicam emulador (qemu, ranchu, Simulator) e não um aparelho físico.",
              "The build properties indicate an emulator (qemu, ranchu, Simulator), not a physical device."),
    "webview": ("O motor/WebView não é compatível com a versão do sistema ou com o navegador declarado.",
                "The engine/WebView is not compatible with the declared system version or browser."),
    "tz": ("O fuso (ou as regras de horário de verão) não combina com o país do IP e o idioma: perfil configurado longe de onde está o proxy.",
           "The timezone (or its daylight-saving rules) does not match the IP country and language: profile configured far from the proxy."),
    "lang": ("O idioma do navegador não combina com o país do IP.",
             "The browser language does not match the IP country."),
    "ip": ("O país do IP é diferente do fuso e do idioma do perfil.",
           "The IP country differs from the profile's timezone and language."),
    "webrtc": ("O IP revelado pelo WebRTC está a milhares de km do IP HTTP: indício de proxy/VPN escondendo o IP real.",
               "The IP leaked by WebRTC is thousands of km from the HTTP IP: a sign of a proxy/VPN hiding the real IP."),
    "rtt": ("O tempo de resposta é menor que o mínimo físico (luz na fibra) para essa distância: o IP real está bem mais perto do que o declarado.",
            "The response time is below the physical minimum (light in fiber) for that distance: the real IP is much closer than declared."),
    "asn": ("O IP pertence a um datacenter/VPN, e não a uma operadora móvel ou provedor residencial.",
            "The IP belongs to a datacenter/VPN, not to a mobile carrier or residential provider."),
}


def why(key: str, lang: str) -> str:
    return WHY[key][0 if lang == "pt" else 1]


# --------------------------------------------------------------------------
# Geração de usuários e ligações ("bracinhos")
# --------------------------------------------------------------------------
def build_user(idx: int, seed: int, selected: list[str], rate: float, intensity: float, fixed: bool = False) -> dict:
    """rate, intensity em [0,1]. `selected` mantém a ordem canônica de ATTRS.
    fixed=True aplica o "ajuste": todos os valores voltam a ser coerentes."""
    rng = random.Random(f"{seed}:{idx}:profile")
    ctx = dict(p=rng.choice(PROFILES), loc=rng.choice(LOCS))
    has_chim = (not fixed) and random.Random(f"{seed}:{idx}:chim").random() < rate
    u = {k: random.Random(f"{seed}:{idx}:{k}:u").random() for k in selected}
    swap = {k for k in selected if u[k] < intensity} if has_chim else set()
    if has_chim and selected and not swap:
        swap = {min(selected, key=lambda k: u[k])}
    attrs = []
    for k in selected:
        text, ok = ATTR[k]["fn"](ctx, random.Random(f"{seed}:{idx}:{k}:v"), k in swap)
        attrs.append(dict(key=k, text=text, ok=bool(ok)))
    p = ctx["p"]
    return dict(
        id=idx + 1, name=p["name"], model=p["model"], os=p["os_ver"], browser=p["browser"],
        country=ctx["loc"]["cc"], attrs=attrs, feasible=all(a["ok"] for a in attrs), fixed=bool(fixed),
    )


def build_links(users: list[dict]) -> list[dict]:
    """Encadeia os usuários com quimera (A-B-C): cada um liga ao usuário anterior com quem mais
    compartilha campos incoerentes. Valor idêntico = ligação forte; só o mesmo campo = fraca.
    Sem quimera, ou sem campo em comum, não há ligação."""
    bad = [u for u in users if not u["feasible"]]
    links = []
    for j, uj in enumerate(bad):
        bj = {a["key"]: a["text"] for a in uj["attrs"] if not a["ok"]}
        best = None
        for ui in bad[:j]:
            bi = {a["key"]: a["text"] for a in ui["attrs"] if not a["ok"]}
            shared = [k for k in bj if k in bi]
            if not shared:
                continue
            strong = [k for k in shared if bi[k] == bj[k]]
            score = (len(strong), len(shared), ui["id"])
            if best is None or score > best[0]:
                best = (score, ui, shared, strong)
        if best:
            _, ui, shared, strong = best
            key = strong[0] if strong else shared[0]
            links.append(dict(a=ui["id"], b=uj["id"], key=key, strong=bool(strong), shared=shared,
                              value=bj[key] if strong else ""))
    return links


R_T = {
    "en": dict(user="User", feasible="FEASIBLE", chimera="CHIMERA", tag="CHIMERA", empty="no attributes selected",
               fixed="✔ adjusted", chip_strong="Same fake value: {attr}", chip_weak="Same inconsistent field: {attr}",
               leg_strong="solid red arm = same fake value", leg_weak="dotted amber arm = same field, different values"),
    "pt": dict(user="Usuário", feasible="FACTÍVEL", chimera="QUIMERA", tag="QUIMERA", empty="nenhum atributo selecionado",
               fixed="✔ ajustado", chip_strong="Mesmo valor falso: {attr}", chip_weak="Mesmo campo incoerente: {attr}",
               leg_strong="braço vermelho contínuo = mesmo valor falso", leg_weak="braço âmbar pontilhado = mesmo campo, valores diferentes"),
}


def link_chip(link: dict, lang: str) -> str:
    t = R_T[lang]
    return (t["chip_strong"] if link["strong"] else t["chip_weak"]).format(attr=label(link["key"], lang))


def link_text(link: dict, lang: str) -> str:
    a, b, lab = link["a"], link["b"], label(link["key"], lang)
    rule = ATTR[link["key"]]["rule"]
    if link["strong"]:
        val = link["value"] if len(link["value"]) <= 60 else link["value"][:57] + "…"
        if lang == "pt":
            return (f"Usuário #{a} e #{b} mostram o MESMO valor falso em «{lab}» ({val}). Contas legítimas quase nunca "
                    f"repetem o mesmo valor impossível: sugere o mesmo script ou modelo de perfil de bot. (Regra: {rule})")
        return (f"User #{a} and #{b} show the SAME fake value in «{lab}» ({val}). Legitimate accounts almost never "
                f"repeat the same impossible value: it suggests the same script or bot profile template. (Rule: {rule})")
    extra = ""
    if len(link["shared"]) > 1:
        labs = ", ".join(label(k, lang) for k in link["shared"])
        extra = f" (campos em comum: {labs})" if lang == "pt" else f" (shared fields: {labs})"
    if lang == "pt":
        return (f"Usuário #{a} e #{b} têm incoerência no mesmo campo «{lab}», mas com valores diferentes{extra}. Sozinho é um sinal "
                f"fraco; se o padrão se repetir em várias contas na mesma janela, indica uma 'fábrica' que varia o campo para "
                f"escapar de regras de igualdade exata (o encadeamento A–B–C da regra TransitiveClusterChaining).")
    return (f"User #{a} and #{b} are inconsistent in the same field «{lab}», but with different values{extra}. Alone it is a "
            f"weak signal; if the pattern repeats across several accounts in the same window, it indicates a 'farm' that varies "
            f"the field to escape exact-match rules (the A–B–C chaining of the TransitiveClusterChaining rule).")


# --------------------------------------------------------------------------
# Palco HTML: celulares + braços (SVG) + chips explicativos
# --------------------------------------------------------------------------
COLS = 3
PHONE_W, PHONE_H, GAP_X, GAP_Y, STAGE_PAD = 290, 620, 120, 70, 36

STAGE_CSS = """
*{box-sizing:border-box}
html,body{margin:0;background:transparent;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
#stage{position:relative;min-width:1010px;padding:__PAD__px 20px;border-radius:22px;overflow:hidden;
  background:radial-gradient(1200px 500px at 50% 0%,#141c2b 0%,#0a0e15 70%);border:1px solid #1b2433}
#grid{position:relative;z-index:2;display:grid;grid-template-columns:repeat(__COLS__,__PW__px);
  column-gap:__GX__px;row-gap:__GY__px;justify-content:center}
#arms{position:absolute;left:0;top:0;z-index:1;pointer-events:none}
#chips{position:absolute;left:0;top:0;width:100%;height:100%;z-index:3;pointer-events:none}
.phone{width:__PW__px;height:__PH__px;border-radius:40px;background:#0d1117;border:6px solid #202938;
  position:relative;overflow:hidden;display:flex;flex-direction:column}
.phone.feasible{animation:pulse 1.8s ease-in-out infinite}
@keyframes pulse{0%,100%{box-shadow:0 0 8px 2px rgba(135,206,250,.30)}50%{box-shadow:0 0 38px 14px rgba(135,206,250,.95)}}
.notch{width:96px;height:20px;background:#202938;border-radius:0 0 14px 14px;margin:0 auto;flex:none}
.head{padding:8px 14px;border-bottom:1px solid #1c2430;flex:none}
.uid{font-size:15px;font-weight:700;color:#e6edf3;display:flex;align-items:center;gap:8px}
.tag{font-size:9px;font-weight:700;letter-spacing:.05em;padding:2px 8px;border-radius:999px;background:#87cefa;color:#06283d}
.sub{font-size:11px;color:#8b98a9;margin-top:2px}
.screen{flex:1;overflow-y:auto;scrollbar-width:thin;scrollbar-color:#2a3546 transparent}
.row{padding:6px 14px;border-bottom:1px solid #161d28}
.lbl{display:block;font-size:9.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#7d8da1}
.val{display:block;font-family:"JetBrains Mono",Menlo,Consolas,"DejaVu Sans Mono",monospace;font-size:10.5px;
  color:#d7e2ee;word-break:break-word;margin-top:1px}
.why{display:block;font-size:9.5px;font-style:italic;line-height:1.35;margin-top:4px;opacity:.95}
.row.bad{animation:blink .9s ease-in-out infinite}
.row.bad .lbl,.row.bad .val,.row.bad .why{color:inherit}
@keyframes blink{0%,100%{background:rgba(255,40,40,.10);color:#ff9a9a}50%{background:rgba(255,40,40,.78);color:#fff}}
.empty{padding:24px 14px;color:#6b7a8c;font-size:12px;text-align:center}
.foot{padding:9px;text-align:center;border-top:1px solid #1c2430;flex:none}
.pill{display:inline-block;padding:4px 14px;border-radius:999px;font-size:11px;font-weight:700;letter-spacing:.06em}
.pill.ok{background:#87cefa;color:#06283d}
.pill.bad{background:#e63946;color:#fff}
path.arm{fill:none;stroke-linecap:round}
path.arm.strong{stroke:#ff5c5c;stroke-width:3.2;stroke-dasharray:12 6;animation:flow 1s linear infinite;filter:drop-shadow(0 0 4px rgba(255,92,92,.7))}
path.arm.weak{stroke:#ffb454;stroke-width:2.6;stroke-dasharray:1 8;animation:flow 1.6s linear infinite}
@keyframes flow{to{stroke-dashoffset:-36}}
.chip{position:absolute;transform:translate(-50%,-50%);width:max-content;max-width:108px;padding:4px 7px;border-radius:9px;
  font:600 9.5px/1.25 Inter,system-ui,sans-serif;text-align:center;pointer-events:auto;cursor:help}
.chip.strong{background:#3b1217;border:1px solid #ff5c5c;color:#ffd6d6}
.chip.weak{background:#35260b;border:1px solid #ffb454;color:#ffe3b8}
"""

STAGE_JS = """
(function(){
var stage=document.getElementById('stage'),svg=document.getElementById('arms'),chips=document.getElementById('chips');
var NS='http://www.w3.org/2000/svg';
function box(el){var r=el.getBoundingClientRect(),s=stage.getBoundingClientRect();
  return{l:r.left-s.left,r:r.right-s.left,t:r.top-s.top,b:r.bottom-s.top,cx:(r.left+r.right)/2-s.left,cy:(r.top+r.bottom)/2-s.top};}
function rowY(u,k){var row=document.querySelector('[data-u="'+u+'"][data-k="'+k+'"]'),sc=document.querySelector('#ph'+u+' .screen');
  if(!row||!sc)return null;var r=box(row),s=box(sc);return Math.min(Math.max(r.cy,s.t+14),s.b-14);}
function dot(x,y,c){var d=document.createElementNS(NS,'circle');d.setAttribute('cx',x);d.setAttribute('cy',y);d.setAttribute('r',5);
  d.setAttribute('fill',c);svg.appendChild(d);}
function draw(){
  svg.setAttribute('width',stage.scrollWidth);svg.setAttribute('height',stage.scrollHeight);
  svg.innerHTML='';chips.innerHTML='';
  EDGES.forEach(function(e,i){
    var pa=document.getElementById('ph'+e.a),pb=document.getElementById('ph'+e.b);if(!pa||!pb)return;
    var A=box(pa),B=box(pb),x1,y1,x2,y2,d,cx,cy;
    if(Math.abs(B.cx-A.cx)>40){
      var s=B.cx>A.cx?1:-1;x1=s>0?A.r:A.l;x2=s>0?B.l:B.r;
      y1=rowY(e.a,e.key);if(y1===null)y1=A.cy;y2=rowY(e.b,e.key);if(y2===null)y2=B.cy;
      var k=Math.max(50,Math.abs(x2-x1)/2);
      d='M'+x1+','+y1+' C'+(x1+s*k)+','+y1+' '+(x2-s*k)+','+y2+' '+x2+','+y2;
      var t=Math.min(.5,62/Math.max(1,Math.abs(x2-x1))),u=1-t;
      cx=u*u*u*x1+3*u*u*t*(x1+s*k)+3*u*t*t*(x2-s*k)+t*t*t*x2;
      cy=u*u*u*y1+3*u*u*t*y1+3*u*t*t*y2+t*t*t*y2+((i%3)-1)*16;
    }else{
      var v=B.cy>A.cy?1:-1;x1=A.cx;x2=B.cx;y1=v>0?A.b:A.t;y2=v>0?B.t:B.b;
      var kk=Math.max(30,Math.abs(y2-y1)/2);
      d='M'+x1+','+y1+' C'+x1+','+(y1+v*kk)+' '+x2+','+(y2-v*kk)+' '+x2+','+y2;
      cx=(x1+x2)/2;cy=(y1+y2)/2;
    }
    var p=document.createElementNS(NS,'path');p.setAttribute('d',d);p.setAttribute('class','arm '+(e.strong?'strong':'weak'));
    svg.appendChild(p);var c=e.strong?'#ff5c5c':'#ffb454';dot(x1,y1,c);dot(x2,y2,c);
    var ch=document.createElement('div');ch.className='chip '+(e.strong?'strong':'weak');ch.textContent=e.chip;ch.title=e.tip;
    ch.style.left=cx+'px';ch.style.top=cy+'px';chips.appendChild(ch);
  });
}
draw();setTimeout(draw,120);setTimeout(draw,600);
window.addEventListener('resize',draw);
document.querySelectorAll('.screen').forEach(function(s){s.addEventListener('scroll',draw);});
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(draw);}
})();
"""


def _device_line(user: dict) -> str:
    return user["name"] if user["name"] == user["model"] else f"{user['name']} · {user['model']}"


def _phone_card(u: dict, lang: str) -> str:
    t = R_T[lang]
    rows = []
    for a in u["attrs"]:
        lab, val = escape(label(a["key"], lang)), escape(a["text"])
        if a["ok"]:
            rows.append(f'<div class="row" data-u="{u["id"]}" data-k="{a["key"]}"><span class="lbl">{lab}</span>'
                        f'<span class="val">{val}</span></div>')
        else:
            reason = escape(why(a["key"], lang))
            rows.append(f'<div class="row bad" data-u="{u["id"]}" data-k="{a["key"]}"><span class="lbl">{lab}</span>'
                        f'<span class="val">{val}</span><span class="why">↳ {reason}</span></div>')
    body = "".join(rows) or f'<div class="empty">{escape(t["empty"])}</div>'
    n_bad = sum(not a["ok"] for a in u["attrs"])
    pill = (f'<span class="pill ok">{t["feasible"]}</span>' if u["feasible"]
            else f'<span class="pill bad">{t["chimera"]} ×{n_bad}</span>')
    tag = f'<span class="tag">{escape(t["fixed"])}</span>' if u.get("fixed") else ""
    cls = "feasible" if u["feasible"] else "bad"
    return (
        f'<div class="phone {cls}" id="ph{u["id"]}"><div class="notch"></div>'
        f'<div class="head"><div class="uid">{t["user"]} #{u["id"]}{tag}</div>'
        f'<div class="sub">{escape(_device_line(u))}</div>'
        f'<div class="sub">{escape(u["os"])} · {escape(u["browser"])} · {u["country"]}</div></div>'
        f'<div class="screen">{body}</div><div class="foot">{pill}</div></div>'
    )


def stage_height(n_users: int) -> int:
    rows = max(1, -(-n_users // COLS))
    return rows * PHONE_H + (rows - 1) * GAP_Y + 2 * STAGE_PAD + 6


def stage_html(users: list[dict], links: list[dict], lang: str) -> str:
    css = (STAGE_CSS.replace("__PAD__", str(STAGE_PAD)).replace("__COLS__", str(COLS)).replace("__PW__", str(PHONE_W))
           .replace("__PH__", str(PHONE_H)).replace("__GX__", str(GAP_X)).replace("__GY__", str(GAP_Y)))
    edges = [dict(a=l["a"], b=l["b"], key=l["key"], strong=l["strong"], chip=link_chip(l, lang), tip=link_text(l, lang))
            for l in links]
    data = json.dumps(edges, ensure_ascii=False).replace("</", "<\\/")
    cards = "".join(_phone_card(u, lang) for u in users)
    return (f"<style>{css}</style><div id='stage'><svg id='arms'></svg><div id='chips'></div>"
            f"<div id='grid'>{cards}</div></div><script>var EDGES={data};{STAGE_JS}</script>")


# --------------------------------------------------------------------------
# Renderizador PNG (Pillow) - estático, com porquês e braços
# --------------------------------------------------------------------------
BG = (10, 14, 20)
RED, AMBER = (255, 92, 92), (255, 180, 84)


def load_font(size: int, mono: bool = False, bold: bool = False):
    if mono:
        names = ["DejaVuSansMono.ttf", "consola.ttf", "Menlo.ttc", "Courier New.ttf", "LiberationMono-Regular.ttf"]
    elif bold:
        names = ["DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "LiberationSans-Bold.ttf"]
    else:
        names = ["DejaVuSans.ttf", "arial.ttf", "Arial.ttf", "LiberationSans-Regular.ttf"]
    dirs = ["", "/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", "/usr/share/fonts/truetype/liberation/",
            "C:/Windows/Fonts/", "/Library/Fonts/", "/System/Library/Fonts/Supplemental/", "/System/Library/Fonts/"]
    for n in names:
        for d in dirs:
            try:
                return ImageFont.truetype(d + n, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    out, cur = [], ""
    for ch in text:
        if cur and draw.textlength(cur + ch, font=font) > max_w:
            sp = cur.rfind(" ")
            if sp > 0 and ch != " ":
                out.append(cur[:sp])
                cur = cur[sp + 1:] + ch
            else:
                out.append(cur)
                cur = ch
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out or [""]


PNG_W, PNG_M = 380, 46


def render_phone(user: dict, lang: str, anchors: dict | None = None) -> Image.Image:
    """Se `anchors` (dict) for passado, recebe o y (na imagem) central de cada linha e a caixa do corpo."""
    t = R_T[lang]
    W, M, PAD = PNG_W, PNG_M, 18
    f_h, f_s = load_font(22, bold=True), load_font(13)
    f_l, f_v, f_p, f_w = load_font(11, bold=True), load_font(13, mono=True), load_font(14, bold=True), load_font(11)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    inner = W - 2 * PAD - 12
    blocks = []
    for a in user["attrs"]:
        lines = _wrap(probe, a["text"], f_v, inner)
        wl = [] if a["ok"] else _wrap(probe, "↳ " + why(a["key"], lang), f_w, inner)
        blocks.append((a, lines, wl, 24 + 17 * len(lines) + ((6 + 14 * len(wl)) if wl else 0) + 8))
    head_h, foot_h = 112, 62
    body_h = sum(b[3] for b in blocks) or 56
    H = head_h + body_h + foot_h
    S = (W + 2 * M, H + 2 * M)

    img = Image.new("RGB", S, BG)
    if user["feasible"]:
        glow = Image.new("RGB", S, BG)
        ImageDraw.Draw(glow).rounded_rectangle([M - 8, M - 8, M + W + 8, M + H + 8], radius=50, fill=(135, 206, 250))
        img = glow.filter(ImageFilter.GaussianBlur(16))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([M, M, M + W, M + H], radius=44, fill=(13, 17, 23), outline=(32, 41, 56), width=6)
    d.rounded_rectangle([M + W // 2 - 50, M + 4, M + W // 2 + 50, M + 22], radius=9, fill=(32, 41, 56))

    x0, y = M + PAD, M + 30
    d.text((x0, y), f"{t['user']} #{user['id']}", font=f_h, fill=(230, 237, 243))
    if user.get("fixed"):
        tx = x0 + d.textlength(f"{t['user']} #{user['id']}", font=f_h) + 12
        tw = d.textlength(t["fixed"], font=f_w)
        d.rounded_rectangle([tx, y + 4, tx + tw + 16, y + 24], radius=10, fill=(135, 206, 250))
        d.text((tx + 8, y + 7), t["fixed"], font=f_w, fill=(6, 40, 61))
    d.text((x0, y + 30), _device_line(user), font=f_s, fill=(139, 152, 169))
    d.text((x0, y + 50), f"{user['os']} · {user['browser']} · {user['country']}", font=f_s, fill=(139, 152, 169))

    y = M + head_h
    d.line([(M + 8, y - 4), (M + W - 8, y - 4)], fill=(28, 36, 48), width=1)
    if not blocks:
        d.text((x0, y + 16), t["empty"], font=f_s, fill=(107, 122, 140))
    for a, lines, wl, h in blocks:
        bad = not a["ok"]
        if bad:
            d.rectangle([M + 8, y, M + W - 8, y + h - 2], fill=(168, 32, 40))
        d.text((x0, y + 5), label(a["key"], lang).upper(), font=f_l, fill=(255, 255, 255) if bad else (125, 141, 161))
        if bad:
            tw = d.textlength(t["tag"], font=f_l)
            d.text((M + W - PAD - tw, y + 5), t["tag"], font=f_l, fill=(255, 214, 214))
        for i, ln in enumerate(lines):
            d.text((x0, y + 22 + 17 * i), ln, font=f_v, fill=(255, 255, 255) if bad else (215, 226, 238))
        for i, ln in enumerate(wl):
            d.text((x0, y + 22 + 17 * len(lines) + 6 + 14 * i), ln, font=f_w, fill=(255, 222, 222))
        if anchors is not None:
            anchors[a["key"]] = y + h // 2
        y += h
    if not blocks:
        y += body_h

    n_bad = sum(not a["ok"] for a in user["attrs"])
    txt = t["feasible"] if user["feasible"] else f"{t['chimera']} ×{n_bad}"
    tw = d.textlength(txt, font=f_p)
    py = M + H - foot_h + 14
    fill, fg = ((135, 206, 250), (6, 40, 61)) if user["feasible"] else ((230, 57, 70), (255, 255, 255))
    d.rounded_rectangle([M + W / 2 - tw / 2 - 18, py, M + W / 2 + tw / 2 + 18, py + 30], radius=15, fill=fill)
    d.text((M + W / 2 - tw / 2, py + 6), txt, font=f_p, fill=fg)
    if anchors is not None:
        anchors["_body"] = (M, M + W, M, M + H)
    return img


def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def png_single(user: dict, lang: str) -> bytes:
    return to_png_bytes(render_phone(user, lang))


def _bezier(p0, p1, p2, p3, n=64):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def png_grid(users: list[dict], lang: str, per_row: int = 3) -> bytes:
    links = build_links(users)
    anchors = [dict() for _ in users]
    imgs = [render_phone(u, lang, anchors[i]) for i, u in enumerate(users)]
    cw, spacing = imgs[0].width, 30
    rows = [list(range(i, min(i + per_row, len(imgs)))) for i in range(0, len(imgs), per_row)]
    heights = [max(imgs[i].height for i in r) for r in rows]
    legend_h = 64 if links else 0
    n_cols = min(per_row, len(imgs))
    canvas = Image.new("RGB", (cw * n_cols + spacing * (n_cols - 1), sum(heights) + legend_h), BG)
    pos, y = {}, 0
    for r, h in zip(rows, heights):
        for j, i in enumerate(r):
            pos[i] = (j * (cw + spacing), y)
        y += h

    by_id = {u["id"]: i for i, u in enumerate(users)}
    d = ImageDraw.Draw(canvas)
    chips = []
    for n, lk in enumerate(links):
        ia, ib = by_id[lk["a"]], by_id[lk["b"]]
        (ax, ay), (bx, by) = pos[ia], pos[ib]
        al, ar, at, ab = anchors[ia]["_body"]
        bl, br, bt, bb = anchors[ib]["_body"]
        A = (ax + al, ax + ar, ay + at, ay + ab)
        B = (bx + bl, bx + br, by + bt, by + bb)
        acx, bcx = (A[0] + A[1]) / 2, (B[0] + B[1]) / 2
        color = RED if lk["strong"] else AMBER
        if abs(bcx - acx) > 40:
            s = 1 if bcx > acx else -1
            x1, x2 = (A[1] if s > 0 else A[0]), (B[0] if s > 0 else B[1])
            y1 = ay + anchors[ia].get(lk["key"], (at + ab) // 2)
            y2 = by + anchors[ib].get(lk["key"], (bt + bb) // 2)
            k = max(50, abs(x2 - x1) / 2)
            pts = _bezier((x1, y1), (x1 + s * k, y1), (x2 - s * k, y2), (x2, y2))
            ci = max(1, min(len(pts) // 2, int(len(pts) * min(.5, 62 / max(1, abs(x2 - x1))))))
            chip_xy = (pts[ci][0], pts[ci][1] + ((n % 3) - 1) * 16)
        else:
            v = 1 if (B[2] + B[3]) > (A[2] + A[3]) else -1
            x1, x2 = acx, bcx
            y1, y2 = (A[3] if v > 0 else A[2]), (B[2] if v > 0 else B[3])
            k = max(30, abs(y2 - y1) / 2)
            pts = _bezier((x1, y1), (x1, y1 + v * k), (x2, y2 - v * k), (x2, y2))
            chip_xy = ((x1 + x2) / 2, (y1 + y2) / 2)
        if lk["strong"]:
            d.line(pts, fill=color, width=5, joint="curve")
        else:
            for i in range(0, len(pts), 3):
                px, py = pts[i]
                d.ellipse([px - 2.5, py - 2.5, px + 2.5, py + 2.5], fill=color)
        for px, py in (pts[0], pts[-1]):
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=color)
        chips.append((chip_xy, link_chip(lk, lang), lk["strong"]))

    for i, im in enumerate(imgs):  # celulares por cima dos braços; margens transparentes via máscara
        mask = ImageChops.difference(im, Image.new("RGB", im.size, BG)).convert("L").point(lambda v: 255 if v > 1 else 0)
        canvas.paste(im, pos[i], mask)

    d = ImageDraw.Draw(canvas)
    f_c = load_font(11, bold=True)
    for (cx, cy), text, strong in chips:
        lines = _wrap(d, text, f_c, 100)
        w = max(d.textlength(s, font=f_c) for s in lines) + 14
        h = 14 * len(lines) + 8
        d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=9,
                            fill=(59, 18, 23) if strong else (53, 38, 11), outline=RED if strong else AMBER)
        for i, s in enumerate(lines):
            d.text((cx - d.textlength(s, font=f_c) / 2, cy - h / 2 + 4 + 14 * i), s, font=f_c,
                   fill=(255, 214, 214) if strong else (255, 227, 184))
    if links:
        t = R_T[lang]
        f_g = load_font(13)
        ly = canvas.height - legend_h + 14
        d.line([(30, ly + 8), (70, ly + 8)], fill=RED, width=5)
        d.text((80, ly), t["leg_strong"], font=f_g, fill=(200, 210, 222))
        for k in range(0, 40, 9):
            d.ellipse([30 + k - 2.5, ly + 30 - 2.5, 30 + k + 2.5, ly + 30 + 2.5], fill=AMBER)
        d.text((80, ly + 22), t["leg_weak"], font=f_g, fill=(200, 210, 222))
    return to_png_bytes(canvas)


def png_zip(users: list[dict], lang: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for u in users:
            z.writestr(f"fake_user_{u['id']:02d}.png", png_single(u, lang))
    return buf.getvalue()


# ==========================================================================
# INTERFACE STREAMLIT
# ==========================================================================
st.set_page_config(page_title="Mobile Finger Prints", page_icon="📱", layout="wide")

T = {
    "en": dict(
        title="Mobile Finger Prints",
        subtitle="Synthetic phones that show why an account looks like a bot, and how suspicious accounts get linked.",
        lang_btn="🇧🇷 Português", reset="↺ Reset",
        g_red="Blinking red line = chimera: this value contradicts the rest of the phone",
        g_blue="Pulsing light-blue glow = every value is consistent (feasible)",
        g_strong="Solid red arm = both phones share the SAME fake value",
        g_weak="Dotted amber arm = same field is inconsistent, with different values",
        s1="Choose the chimera layers", s1h="Each layer is a part of the device that a bot may fake badly.",
        s2="Pick the variables to check",
        s2h="Open a layer and tick what you want to see inside the phones. Hover a box to see the related detection rule.",
        s3="Simulate", s3h="Choose how many phones to create and how often they carry chimeras.",
        users="Phones (users)", users_help="How many simulated users appear on the stage.",
        rate="Phones with chimeras (%)", rate_help="Share of phones that receive at least one chimera.",
        intensity="Fields swapped in them (%)", intensity_help="Of the ticked variables, how many are swapped in a chimeric phone.",
        regen="🎲 New random set",
        stage="Simulated users", stage_h="Scroll inside a phone to see all its fields. Hover an arm label for the full explanation.",
        links="Why are these phones connected?",
        no_links="No arms right now: there are no chimeras, or the chimeric phones do not share any field. "
                 "Raise “Phones with chimeras” or tick more variables.",
        actions="Actions per phone", adjust="🛠 Adjust", undo="↩ Undo",
        adjust_help="Replaces this phone's chimeras with coherent values: it turns blue and its arms disappear.",
        adjust_all="🛠 Adjust all chimeras", undo_all="↩ Undo all adjustments",
        export="Export",
        export_all_png="⬇ All users (1 PNG, with arms)", export_all_zip="⬇ All users (ZIP of PNGs)",
        export_one="⬇ PNG", no_attrs="Select at least one layer and one variable to see attributes inside the phones.",
        no_layers="No layer selected. Pick at least one layer in step 1.",
        png_note="PNG exports are static: chimera lines are solid red, the feasible glow is solid light blue and arms are drawn in the all-users image.",
        disclaimer="All data is synthetic and illustrative. Replace the catalogs in this file with measurements from your own "
                   "legitimate traffic before using it to calibrate real rules.",
        selected="selected", rule="Related rule", all="All", none="None", fixed_tag="adjusted",
    ),
    "pt": dict(
        title="Chimera Lab",
        subtitle="Celulares sintéticos que mostram por que uma conta parece bot, e como contas suspeitas ficam ligadas entre si.",
        lang_btn="🇺🇸 English", reset="↺ Resetar",
        g_red="Linha vermelha piscante = quimera: este valor contradiz o resto do celular",
        g_blue="Brilho azul claro pulsando = todos os valores são coerentes (factível)",
        g_strong="Braço vermelho contínuo = os dois celulares têm o MESMO valor falso",
        g_weak="Braço âmbar pontilhado = o mesmo campo é incoerente, com valores diferentes",
        s1="Escolha as camadas de quimera", s1h="Cada camada é uma parte do aparelho que um bot pode falsificar mal.",
        s2="Escolha as variáveis a verificar",
        s2h="Abra uma camada e marque o que quer ver dentro dos celulares. Passe o mouse numa caixa para ver a regra de detecção relacionada.",
        s3="Simule", s3h="Escolha quantos celulares criar e com que frequência eles carregam quimeras.",
        users="Celulares (usuários)", users_help="Quantos usuários simulados aparecem no palco.",
        rate="Celulares com quimera (%)", rate_help="Parcela dos celulares que recebe ao menos uma quimera.",
        intensity="Campos trocados neles (%)", intensity_help="Das variáveis marcadas, quantas são trocadas num celular com quimera.",
        regen="🎲 Novo sorteio",
        stage="Usuários simulados", stage_h="Role dentro do celular para ver todos os campos. Passe o mouse no rótulo de um braço para ler a explicação completa.",
        links="Por que estes celulares estão conectados?",
        no_links="Sem braços agora: não há quimeras, ou os celulares com quimera não compartilham nenhum campo. "
                 "Aumente “Celulares com quimera” ou marque mais variáveis.",
        actions="Ações por celular", adjust="🛠 Ajustar", undo="↩ Desfazer",
        adjust_help="Troca as quimeras deste celular por valores coerentes: ele fica azul e seus braços desaparecem.",
        adjust_all="🛠 Ajustar todas as quimeras", undo_all="↩ Desfazer todos os ajustes",
        export="Exportar",
        export_all_png="⬇ Todos os usuários (1 PNG, com braços)", export_all_zip="⬇ Todos os usuários (ZIP de PNGs)",
        export_one="⬇ PNG", no_attrs="Selecione ao menos uma camada e uma variável para ver atributos dentro dos celulares.",
        no_layers="Nenhuma camada selecionada. Escolha ao menos uma no passo 1.",
        png_note="Os PNG são estáticos: linhas de quimera em vermelho sólido, brilho factível em azul claro fixo e os braços aparecem na imagem de todos os usuários.",
        disclaimer="Todos os dados são sintéticos e ilustrativos. Troque os catálogos neste arquivo por medições do seu "
                   "próprio tráfego legítimo antes de usar na calibração de regras reais.",
        selected="selecionadas", rule="Regra relacionada", all="Todas", none="Nenhuma", fixed_tag="ajustado",
    ),
}

CSS = """
<style>
.block-container{max-width:1280px;padding-top:2.2rem}
.hero{margin-bottom:.4rem}
.hero h1{font-size:2.3rem;font-weight:800;margin:0;background:linear-gradient(90deg,#87cefa,#c084fc 55%,#ff6b81);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{margin:.2rem 0 0;opacity:.75;font-size:1rem}
.legend{display:flex;flex-wrap:wrap;gap:.5rem;margin:.6rem 0 1.1rem}
.lg{display:inline-flex;align-items:center;gap:.45rem;padding:.35rem .8rem;border-radius:999px;font-size:.82rem;font-weight:600;border:1px solid}
.lg i{width:.65rem;height:.65rem;border-radius:50%;display:inline-block}
.lg.red{background:rgba(230,57,70,.12);border-color:rgba(230,57,70,.45);color:#e63946}.lg.red i{background:#e63946}
.lg.blue{background:rgba(56,164,224,.12);border-color:rgba(56,164,224,.5);color:#2b9bd8}.lg.blue i{background:#87cefa}
.lg.strong{background:rgba(255,92,92,.12);border-color:rgba(255,92,92,.5);color:#e5484d}.lg.strong i{background:#ff5c5c}
.lg.weak{background:rgba(255,180,84,.14);border-color:rgba(214,140,40,.55);color:#c77d12}.lg.weak i{background:#ffb454}
.step{display:flex;align-items:center;gap:.65rem;font-size:1.12rem;font-weight:700;margin:.1rem 0 .15rem}
.step .n{width:1.8rem;height:1.8rem;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;
  background:linear-gradient(135deg,#38a4e0,#8b5cf6);color:#fff;font-size:.95rem;font-weight:800}
.hint{opacity:.68;font-size:.88rem;margin:0 0 .8rem 2.45rem}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px}
div[data-testid="stExpander"]{border-radius:14px;margin-bottom:.35rem}
div[data-testid="stExpander"] summary{font-weight:600}
.stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:600;padding:.45rem 1rem}
.why-item{padding:.7rem .9rem;border-radius:12px;margin-bottom:.55rem;border-left:5px solid;font-size:.92rem;line-height:1.45}
.why-item.strong{background:rgba(255,92,92,.10);border-color:#ff5c5c}
.why-item.weak{background:rgba(255,180,84,.12);border-color:#ffb454}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


def defaults() -> dict:
    d = {"types": list(CATS), "n_users": 4, "rate": 60, "intensity": 50, "seed": 1, "fixed": []}
    for k in ALL_KEYS:
        d[f"chk_{k}"] = k in DEFAULT_ON
    return d


for _k, _v in defaults().items():
    st.session_state.setdefault(_k, _v)
st.session_state.setdefault("lang", "en")
# Mantém o estado de widgets não renderizados nesta execução (ex.: checkboxes de uma camada desmarcada).
for _k in defaults():
    st.session_state[_k] = st.session_state[_k]


def toggle_lang():
    st.session_state["lang"] = "pt" if st.session_state["lang"] == "en" else "en"


def do_reset():
    st.session_state.update(defaults())


def regenerate():
    st.session_state["seed"] += 1
    st.session_state["fixed"] = []


def set_cat(cat: str, value: bool):
    for a in ATTRS:
        if a["cat"] == cat:
            st.session_state[f"chk_{a['key']}"] = value


def toggle_fix(uid: int):
    fx = set(st.session_state["fixed"])
    fx.symmetric_difference_update({uid})
    st.session_state["fixed"] = sorted(fx)


def fix_all(ids: list):
    st.session_state["fixed"] = sorted(set(st.session_state["fixed"]) | set(ids))


def unfix_all():
    st.session_state["fixed"] = []


def card():
    try:
        return st.container(border=True)
    except TypeError:  # Streamlit antigo, sem border=
        return st.container()


def step(n: int, title: str, hint: str):
    st.markdown(f'<div class="step"><span class="n">{n}</span>{title}</div><div class="hint">{hint}</div>',
                unsafe_allow_html=True)


lang = st.session_state["lang"]
t = T[lang]


@st.cache_data(show_spinner=False)
def cached_single(user_json: str, lang: str) -> bytes:
    return png_single(json.loads(user_json), lang)


@st.cache_data(show_spinner=False)
def cached_grid(users_json: str, lang: str) -> bytes:
    return png_grid(json.loads(users_json), lang, COLS)


@st.cache_data(show_spinner=False)
def cached_zip(users_json: str, lang: str) -> bytes:
    return png_zip(json.loads(users_json), lang)


# ---- Cabeçalho ------------------------------------------------------------
h1, h2, h3 = st.columns([6, 1.3, 1.3])
h1.markdown(f'<div class="hero"><h1>📱 {t["title"]}</h1><p>{t["subtitle"]}</p></div>', unsafe_allow_html=True)
h2.button(t["lang_btn"], on_click=toggle_lang, key="btn_lang")
h3.button(t["reset"], on_click=do_reset, key="btn_reset")

st.markdown(
    f'<div class="legend"><span class="lg red"><i></i>{t["g_red"]}</span><span class="lg blue"><i></i>{t["g_blue"]}</span>'
    f'<span class="lg strong"><i></i>{t["g_strong"]}</span><span class="lg weak"><i></i>{t["g_weak"]}</span></div>',
    unsafe_allow_html=True,
)

# ---- Passo 1: camadas -----------------------------------------------------
with card():
    step(1, t["s1"], t["s1h"])
    if hasattr(st, "pills"):
        st.pills(t["s1"], options=list(CATS), selection_mode="multi", key="types",
                 format_func=lambda c: cat_name(c, lang), label_visibility="collapsed")
    else:
        st.multiselect(t["s1"], options=list(CATS), key="types", format_func=lambda c: cat_name(c, lang),
                       label_visibility="collapsed")

# ---- Passo 2: variáveis (expanders, até 3 colunas) ------------------------
with card():
    step(2, t["s2"], t["s2h"])
    active_types = [c for c in CATS if c in (st.session_state["types"] or [])]
    if not active_types:
        st.info(t["no_layers"])
    for cat in active_types:
        attrs = [a for a in ATTRS if a["cat"] == cat]
        n_on = sum(st.session_state[f"chk_{a['key']}"] for a in attrs)
        with st.expander(f"{cat_name(cat, lang)}   ·   {n_on}/{len(attrs)} {t['selected']}", expanded=False):
            b1, b2, _ = st.columns([1, 1, 6])
            b1.button(t["all"], key=f"all_{cat}", on_click=set_cat, args=(cat, True))
            b2.button(t["none"], key=f"none_{cat}", on_click=set_cat, args=(cat, False))
            cols = st.columns(3)
            for i, a in enumerate(attrs):
                with cols[i % 3]:
                    st.checkbox(label(a["key"], lang), key=f"chk_{a['key']}", help=f"{t['rule']}: {a['rule']}")

selected = [a["key"] for a in ATTRS if a["cat"] in (st.session_state["types"] or []) and st.session_state[f"chk_{a['key']}"]]

# ---- Passo 3: simulação (centro) ------------------------------------------
with card():
    step(3, t["s3"], t["s3h"])
    c1, c2, c3, c4 = st.columns([1.3, 1.3, 1.3, 0.9])
    c1.slider(t["users"], 1, 12, key="n_users", help=t["users_help"])
    c2.slider(t["rate"], 0, 100, key="rate", help=t["rate_help"])
    c3.slider(t["intensity"], 5, 100, key="intensity", help=t["intensity_help"])
    c4.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
    c4.button(t["regen"], on_click=regenerate, key="btn_regen")

fixed_ids = set(st.session_state["fixed"])
users = [
    build_user(i, st.session_state["seed"], selected, st.session_state["rate"] / 100,
               st.session_state["intensity"] / 100, fixed=(i + 1) in fixed_ids)
    for i in range(int(st.session_state["n_users"]))
]
links = build_links(users)
users_json = json.dumps(users, sort_keys=True)

# ---- Palco ----------------------------------------------------------------
st.markdown(f"### {t['stage']}")
st.caption(t["stage_h"])
if not selected:
    st.info(t["no_attrs"])
components.html(stage_html(users, links, lang), height=stage_height(len(users)), scrolling=True)

# ---- Por que conectados ---------------------------------------------------
with card():
    st.markdown(f"**🔗 {t['links']}**")
    if not links:
        st.caption(t["no_links"])
    for lk in links:
        cls = "strong" if lk["strong"] else "weak"
        st.markdown(f'<div class="why-item {cls}"><b>#{lk["a"]} ↔ #{lk["b"]}</b> · {escape(link_chip(lk, lang))}<br>'
                    f'{escape(link_text(lk, lang))}</div>', unsafe_allow_html=True)

# ---- Ações por celular + exportação ---------------------------------------
with card():
    a1, a2, a3 = st.columns([3, 1.6, 1.6])
    a1.markdown(f"**{t['actions']}**")
    bad_ids = [u["id"] for u in users if not u["feasible"]]
    a2.button(t["adjust_all"], key="btn_fix_all", on_click=fix_all, args=(bad_ids,), disabled=not bad_ids,
              help=t["adjust_help"])
    a3.button(t["undo_all"], key="btn_unfix_all", on_click=unfix_all, disabled=not fixed_ids)
    per = 6
    for s in range(0, len(users), per):
        cols = st.columns(per)
        for col, u in zip(cols, users[s:s + per]):
            with col:
                dot = "🔵" if u["feasible"] else "🔴"
                st.markdown(f"**{dot} #{u['id']}**")
                st.download_button(t["export_one"], data=cached_single(json.dumps(u, sort_keys=True), lang),
                                   file_name=f"fake_user_{u['id']:02d}.png", mime="image/png", key=f"dl_{u['id']}")
                if (not u["feasible"]) or u["fixed"]:
                    st.button(t["undo"] if u["fixed"] else t["adjust"], key=f"fix_{u['id']}",
                              on_click=toggle_fix, args=(u["id"],), help=t["adjust_help"])
    st.markdown(f"**{t['export']}**")
    e1, e2, _ = st.columns([1.4, 1.4, 3])
    e1.download_button(t["export_all_png"], data=cached_grid(users_json, lang), file_name="fake_users_all.png",
                       mime="image/png", key="dl_all_png")
    e2.download_button(t["export_all_zip"], data=cached_zip(users_json, lang), file_name="fake_users_png.zip",
                       mime="application/zip", key="dl_all_zip")

st.caption(t["png_note"])
st.caption(t["disclaimer"])
