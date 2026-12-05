"""Interactive 60fps HTML5 Canvas, 3D parallax, and Apple-style scroll motion components."""
from __future__ import annotations

import base64
import html as html_lib
from functools import lru_cache
from pathlib import Path

import streamlit.components.v1 as components

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"


@lru_cache(maxsize=6)
def load_static_data_uri(filename: str) -> str:
    """Load an image from static/ as an inline data URI for reliable iframe rendering."""
    path = STATIC_DIR / filename
    if not path.exists():
        return ""
    mime = "image/webp" if path.suffix.lower() == ".webp" else "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def render_apple_keynote_stage() -> None:
    """Render an interactive 60fps Apple-style product showcase with moving PNGs, 3D tilt, and animated waveforms."""
    hero_uri = load_static_data_uri("studio-hero.webp")
    mic_uri = load_static_data_uri("studio-mic.webp")
    mobile_uri = load_static_data_uri("studio-mobile.webp")

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: 100%;
    overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Helvetica Neue", sans-serif;
    background: transparent;
    -webkit-font-smoothing: antialiased;
  }}
  .stage {{
    position: relative;
    width: 100%;
    height: 470px;
    border-radius: 28px;
    overflow: hidden;
    background: #000000;
    color: #F5F5F7;
    border: 1px solid rgba(0, 0, 0, 0.12);
    transition: background 0.8s cubic-bezier(0.22, 1, 0.36, 1), color 0.8s cubic-bezier(0.22, 1, 0.36, 1);
    perspective: 1200px;
    user-select: none;
  }}
  .stage.is-light {{
    background: #F5F5F7;
    color: #1D1D1F;
    border-color: rgba(0, 0, 0, 0.08);
  }}
  canvas#aurora {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    opacity: 0.92;
    transition: opacity 0.6s ease;
  }}
  .stage.is-light canvas#aurora {{
    opacity: 0.25;
  }}
  .slides {{
    position: relative;
    z-index: 2;
    width: 100%;
    height: 100%;
  }}
  .slide {{
    position: absolute;
    inset: 0;
    display: grid;
    grid-template-columns: 1.02fr 1fr;
    align-items: center;
    gap: 24px;
    padding: 36px 44px 72px 44px;
    opacity: 0;
    pointer-events: none;
    transform: translateY(22px) scale(0.98);
    transition: opacity 0.75s cubic-bezier(0.22, 1, 0.36, 1), transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
  }}
  .slide.active {{
    opacity: 1;
    pointer-events: auto;
    transform: translateY(0) scale(1);
  }}
  .copy {{
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}
  .eyebrow {{
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #2997FF;
  }}
  .stage.is-light .eyebrow {{ color: #0071E3; }}
  .title {{
    font-size: clamp(28px, 3.6vw, 44px);
    line-height: 1.06;
    font-weight: 600;
    letter-spacing: -0.035em;
    background: linear-gradient(180deg, #FFFFFF 0%, #B8B8BE 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .stage.is-light .title {{
    background: linear-gradient(180deg, #1D1D1F 0%, #515154 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .subtitle {{
    font-size: 15px;
    line-height: 1.5;
    color: #A1A1A6;
    max-width: 440px;
  }}
  .stage.is-light .subtitle {{ color: #6E6E73; }}

  /* Live kinetic beat strip */
  .ticker-pill {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    width: fit-content;
    margin-top: 6px;
    padding: 9px 14px;
    border-radius: 980px;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    backdrop-filter: blur(12px);
    font-size: 12.5px;
    color: #F5F5F7;
  }}
  .stage.is-light .ticker-pill {{
    background: rgba(255, 255, 255, 0.9);
    border-color: rgba(0, 0, 0, 0.09);
    color: #1D1D1F;
  }}
  .pulse-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #30D158;
    box-shadow: 0 0 0 0 rgba(48, 209, 88, 0.7);
    animation: pulseRing 2s infinite;
  }}
  @keyframes pulseRing {{
    0% {{ box-shadow: 0 0 0 0 rgba(48, 209, 88, 0.65); }}
    70% {{ box-shadow: 0 0 0 10px rgba(48, 209, 88, 0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(48, 209, 88, 0); }}
  }}

  /* Animated audio equalizer */
  .eq {{
    display: inline-flex;
    align-items: flex-end;
    gap: 3px;
    height: 16px;
  }}
  .eq span {{
    width: 3px;
    border-radius: 99px;
    background: #2997FF;
    animation: eqBounce 1.1s ease-in-out infinite;
  }}
  .eq span:nth-child(2) {{ animation-delay: 0.15s; }}
  .eq span:nth-child(3) {{ animation-delay: 0.3s; }}
  .eq span:nth-child(4) {{ animation-delay: 0.45s; }}
  .eq span:nth-child(5) {{ animation-delay: 0.6s; }}
  @keyframes eqBounce {{
    0%, 100% {{ height: 4px; opacity: 0.55; }}
    50% {{ height: 16px; opacity: 1; }}
  }}

  /* Floating 3D hardware visual */
  .visual-wrap {{
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    height: 330px;
    transform-style: preserve-3d;
    transition: transform 0.2s ease-out;
  }}
  .hardware-img {{
    max-width: 100%;
    max-height: 315px;
    object-fit: contain;
    border-radius: 20px;
    animation: floatDevice 5.5s ease-in-out infinite;
    will-change: transform;
  }}
  .blend-screen {{ mix-blend-mode: screen; }}
  .blend-multiply {{ mix-blend-mode: multiply; }}
  @keyframes floatDevice {{
    0%, 100% {{ transform: translate3d(0, 0px, 24px) rotateZ(0deg); }}
    50% {{ transform: translate3d(0, -12px, 36px) rotateZ(0.6deg); }}
  }}

  /* Floating glass spec badge over hardware */
  .float-badge {{
    position: absolute;
    bottom: 14px;
    right: 12px;
    padding: 10px 14px;
    border-radius: 16px;
    background: rgba(29, 29, 31, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.16);
    backdrop-filter: blur(18px);
    color: #F5F5F7;
    font-size: 12px;
    line-height: 1.35;
    animation: floatBadge 4.6s ease-in-out infinite;
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.35);
  }}
  .stage.is-light .float-badge {{
    background: rgba(255, 255, 255, 0.86);
    border-color: rgba(0, 0, 0, 0.08);
    color: #1D1D1F;
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.10);
  }}
  @keyframes floatBadge {{
    0%, 100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-6px); }}
  }}

  /* Bottom Apple Keynote Control Bar */
  .controls {{
    position: absolute;
    z-index: 5;
    bottom: 18px;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 7px 10px;
    border-radius: 980px;
    background: rgba(29, 29, 31, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.14);
    backdrop-filter: saturate(180%) blur(20px);
  }}
  .stage.is-light .controls {{
    background: rgba(255, 255, 255, 0.84);
    border-color: rgba(0, 0, 0, 0.09);
  }}
  .nav-pill {{
    position: relative;
    overflow: hidden;
    border: none;
    background: transparent;
    color: #A1A1A6;
    font-size: 12px;
    font-weight: 500;
    padding: 6px 13px;
    border-radius: 980px;
    cursor: pointer;
    transition: color 0.2s ease, background 0.2s ease;
  }}
  .stage.is-light .nav-pill {{ color: #6E6E73; }}
  .nav-pill.active {{
    color: #FFFFFF;
    background: #0071E3;
  }}
  .stage.is-light .nav-pill.active {{
    color: #FFFFFF;
    background: #0071E3;
  }}
  .play-btn {{
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: none;
    background: rgba(255, 255, 255, 0.14);
    color: #F5F5F7;
    font-size: 11px;
    cursor: pointer;
    display: grid;
    place-items: center;
  }}
  .stage.is-light .play-btn {{
    background: rgba(0, 0, 0, 0.08);
    color: #1D1D1F;
  }}

  @media (max-width: 720px) {{
    .stage {{ height: 520px; }}
    .slide {{
      grid-template-columns: 1fr;
      padding: 24px 22px 74px 22px;
      gap: 12px;
      text-align: center;
    }}
    .copy {{ align-items: center; }}
    .visual-wrap {{ height: 220px; }}
    .hardware-img {{ max-height: 205px; }}
    .float-badge {{ display: none; }}
    .nav-pill {{ padding: 5px 9px; font-size: 11px; }}
  }}
</style>
</head>
<body>
<div class="stage" id="stage">
  <canvas id="aurora"></canvas>
  <div class="slides">
    <div class="slide active" data-theme="dark">
      <div class="copy">
        <div class="eyebrow">01 · Content Studio</div>
        <div class="title">Engineered for viral clarity.</div>
        <div class="subtitle">Turn a single voice note or rough thought into timestamped Reel beats, YouTube story arcs, and SEO captions in seconds.</div>
        <div class="ticker-pill">
          <span class="pulse-dot"></span>
          <span id="script-ticker">0:00–0:03 Hook · Visual B-roll · Spoken Beat</span>
        </div>
      </div>
      <div class="visual-wrap" data-tilt>
        <img class="hardware-img blend-screen" src="{hero_uri}" alt="Creator Studio Display and Lens" />
        <div class="float-badge"><strong>Gemini &amp; OpenAI</strong><br/>Tool-assisted brand memory</div>
      </div>
    </div>

    <div class="slide" data-theme="dark">
      <div class="copy">
        <div class="eyebrow">02 · Natural Voice Engine</div>
        <div class="title">Sounds unmistakably like you.</div>
        <div class="subtitle">Built-in Creator DNA captures your bilingual cadence, audience struggles, and pacing rules — zero generic AI filler.</div>
        <div class="ticker-pill">
          <span class="eq"><span></span><span></span><span></span><span></span><span></span></span>
          <span>Live Brand Voice Calibration</span>
        </div>
      </div>
      <div class="visual-wrap" data-tilt>
        <img class="hardware-img blend-screen" src="{mic_uri}" alt="Studio Condenser Microphone" />
        <div class="float-badge"><strong>Zero clichés</strong><br/>Honest, story-led phrasing</div>
      </div>
    </div>

    <div class="slide" data-theme="light">
      <div class="copy">
        <div class="eyebrow">03 · Web, Desktop &amp; Mobile</div>
        <div class="title">One Creator ID. Every screen.</div>
        <div class="subtitle">Sign in with your username, phone number, or email on the web, in the native desktop app, or installed on your phone.</div>
        <div class="ticker-pill">
          <span class="pulse-dot"></span>
          <span>Private Per-Creator Workspace</span>
        </div>
      </div>
      <div class="visual-wrap" data-tilt>
        <img class="hardware-img blend-multiply" src="{mobile_uri}" alt="Creator Studio Mobile" />
        <div class="float-badge"><strong>iOS · Android · Mac · PC</strong><br/>Installable PWA &amp; Desktop</div>
      </div>
    </div>
  </div>

  <div class="controls">
    <button class="nav-pill active" onclick="goSlide(0)">Studio</button>
    <button class="nav-pill" onclick="goSlide(1)">Voice</button>
    <button class="nav-pill" onclick="goSlide(2)">Devices</button>
    <button class="play-btn" id="playBtn" onclick="togglePlay()" title="Pause/Play">❚❚</button>
  </div>
</div>

<script>
  const stage = document.getElementById('stage');
  const slides = Array.from(document.querySelectorAll('.slide'));
  const pills = Array.from(document.querySelectorAll('.nav-pill'));
  const tilts = Array.from(document.querySelectorAll('[data-tilt]'));
  const playBtn = document.getElementById('playBtn');
  const tickerEl = document.getElementById('script-ticker');
  const tickerPhrases = [
    '0:00–0:03 Hook · Visual B-roll · Spoken Beat',
    'YouTube Arc · Title + Thumbnail Concept',
    'SEO Captions · Searchable Keywords + Tags',
    'Calendar Sync · Planned → Ready → Published'
  ];
  let tickerIdx = 0;
  setInterval(() => {{
    tickerIdx = (tickerIdx + 1) % tickerPhrases.length;
    if (tickerEl) tickerEl.textContent = tickerPhrases[tickerIdx];
  }}, 2600);

  let current = 0;
  let playing = true;
  let timer = null;

  function applySlide(idx) {{
    current = idx;
    slides.forEach((s, i) => s.classList.toggle('active', i === idx));
    pills.forEach((p, i) => p.classList.toggle('active', i === idx));
    stage.classList.toggle('is-light', slides[idx].dataset.theme === 'light');
  }}

  function goSlide(idx) {{
    applySlide(idx);
    restartTimer();
  }}

  function restartTimer() {{
    if (timer) clearInterval(timer);
    if (playing) {{
      timer = setInterval(() => applySlide((current + 1) % slides.length), 5200);
    }}
  }}

  function togglePlay() {{
    playing = !playing;
    playBtn.textContent = playing ? '❚❚' : '▶';
    restartTimer();
  }}

  stage.addEventListener('mousemove', (e) => {{
    const rect = stage.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / rect.width - 0.5;
    const ny = (e.clientY - rect.top) / rect.height - 0.5;
    tilts.forEach((el) => {{
      el.style.transform = `rotateY(${{nx * 14}}deg) rotateX(${{-ny * 10}}deg)`;
    }});
  }});
  stage.addEventListener('mouseleave', () => {{
    tilts.forEach((el) => {{ el.style.transform = 'rotateY(0deg) rotateX(0deg)'; }});
  }});

  // 60fps Apple Titanium Aurora Canvas
  const canvas = document.getElementById('aurora');
  const ctx = canvas.getContext('2d');
  let w = 0, h = 0, t = 0;
  function resize() {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.width = stage.clientWidth * dpr;
    h = canvas.height = stage.clientHeight * dpr;
  }}
  window.addEventListener('resize', resize);
  resize();

  function draw() {{
    t += 0.014;
    ctx.clearRect(0, 0, w, h);
    for (let b = 0; b < 3; b++) {{
      ctx.beginPath();
      const baseY = h * (0.48 + b * 0.1);
      for (let x = 0; x <= w; x += 24) {{
        const y = baseY + Math.sin(x * 0.0028 + t + b * 1.4) * (h * 0.11) + Math.cos(x * 0.0014 - t * 0.7) * (h * 0.06);
        if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }}
      ctx.lineTo(w, h);
      ctx.lineTo(0, h);
      ctx.closePath();
      const grad = ctx.createLinearGradient(0, 0, w, h);
      if (b === 0) {{
        grad.addColorStop(0, 'rgba(0, 113, 227, 0.20)');
        grad.addColorStop(1, 'rgba(94, 92, 230, 0.08)');
      }} else if (b === 1) {{
        grad.addColorStop(0, 'rgba(41, 151, 255, 0.15)');
        grad.addColorStop(1, 'rgba(48, 209, 88, 0.06)');
      }} else {{
        grad.addColorStop(0, 'rgba(255, 255, 255, 0.06)');
        grad.addColorStop(1, 'rgba(0, 113, 227, 0.09)');
      }}
      ctx.fillStyle = grad;
      ctx.fill();
    }}
    requestAnimationFrame(draw);
  }}
  draw();
  restartTimer();
</script>
</body>
</html>"""
    components.html(html, height=480, scrolling=False)


def render_overview_motion_banner(
    display_name: str,
    username: str,
    drafts_count: int,
    scheduled_count: int,
    model_name: str,
) -> None:
    """Render a sleek 60fps Apple Pro hero banner with floating hardware render and live waveform."""
    safe_name = html_lib.escape(display_name)
    safe_user = html_lib.escape(username)
    safe_model = html_lib.escape(model_name)
    hero_uri = load_static_data_uri("studio-hero.webp")
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%; height: 100%; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", sans-serif;
    background: transparent;
    -webkit-font-smoothing: antialiased;
  }}
  .banner {{
    position: relative;
    width: 100%;
    height: 224px;
    border-radius: 26px;
    background: #000000;
    color: #F5F5F7;
    overflow: hidden;
    display: grid;
    grid-template-columns: 1.3fr 0.9fr;
    align-items: center;
    padding: 28px 34px;
    border: 1px solid rgba(0, 0, 0, 0.15);
    perspective: 1000px;
  }}
  canvas#wave {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
  }}
  .left {{
    position: relative;
    z-index: 2;
  }}
  .kicker {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #2997FF;
  }}
  .dot {{
    width: 7px; height: 7px; border-radius: 50%;
    background: #30D158;
    animation: pulse 2s infinite;
  }}
  @keyframes pulse {{
    0% {{ box-shadow: 0 0 0 0 rgba(48, 209, 88, 0.7); }}
    70% {{ box-shadow: 0 0 0 8px rgba(48, 209, 88, 0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(48, 209, 88, 0); }}
  }}
  h1 {{
    margin: 8px 0 8px 0;
    font-size: clamp(26px, 3.2vw, 38px);
    line-height: 1.08;
    font-weight: 600;
    letter-spacing: -0.035em;
    color: #F5F5F7;
  }}
  p {{
    color: #A1A1A6;
    font-size: 14.5px;
    line-height: 1.45;
    max-width: 520px;
  }}
  .meta {{
    margin-top: 12px;
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  }}
  .pill {{
    padding: 5px 11px;
    border-radius: 980px;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    font-size: 11.5px;
    color: #E5E5EA;
  }}
  .right {{
    position: relative;
    z-index: 2;
    display: flex;
    justify-content: flex-end;
    align-items: center;
    height: 100%;
    transition: transform 0.2s ease-out;
  }}
  .right img {{
    max-height: 185px;
    max-width: 100%;
    object-fit: contain;
    mix-blend-mode: screen;
    animation: hoverFloat 5s ease-in-out infinite;
  }}
  @keyframes hoverFloat {{
    0%, 100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-9px); }}
  }}
  @media (max-width: 440px) {{
    .banner {{
      grid-template-columns: 1fr;
      height: 215px;
      padding: 22px;
    }}
    .right {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="banner" id="banner">
  <canvas id="wave"></canvas>
  <div class="left">
    <div class="kicker"><span class="dot"></span> @{safe_user} · Live Studio</div>
    <h1>{safe_name}.</h1>
    <p>Ideate, script, schedule, and review performance signal in one calm workspace.</p>
    <div class="meta">
      <span class="pill">{drafts_count} drafts</span>
      <span class="pill">{scheduled_count} scheduled</span>
      <span class="pill">{safe_model}</span>
    </div>
  </div>
  <div class="right" id="rig">
    <img src="{hero_uri}" alt="Studio Hardware" />
  </div>
</div>
<script>
  const banner = document.getElementById('banner');
  const rig = document.getElementById('rig');
  banner.addEventListener('mousemove', (e) => {{
    const r = banner.getBoundingClientRect();
    const nx = (e.clientX - r.left) / r.width - 0.5;
    const ny = (e.clientY - r.top) / r.height - 0.5;
    rig.style.transform = `translate3d(${{nx * 14}}px, ${{ny * 10}}px, 0) rotateY(${{nx * 10}}deg)`;
  }});
  banner.addEventListener('mouseleave', () => {{
    rig.style.transform = 'translate3d(0,0,0) rotateY(0deg)';
  }});
  const c = document.getElementById('wave');
  const ctx = c.getContext('2d');
  let w = 0, h = 0, t = 0;
  function resize() {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = c.width = banner.clientWidth * dpr;
    h = c.height = banner.clientHeight * dpr;
  }}
  window.addEventListener('resize', resize);
  resize();
  function loop() {{
    t += 0.018;
    ctx.clearRect(0, 0, w, h);
    ctx.beginPath();
    for (let x = 0; x <= w; x += 20) {{
      const y = h * 0.65 + Math.sin(x * 0.004 + t) * (h * 0.14) + Math.cos(x * 0.002 - t * 0.6) * (h * 0.08);
      if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath();
    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, 'rgba(0, 113, 227, 0.22)');
    g.addColorStop(1, 'rgba(41, 151, 255, 0.04)');
    ctx.fillStyle = g;
    ctx.fill();
    requestAnimationFrame(loop);
  }}
  loop();
</script>
</body>
</html>"""
    components.html(html, height=232, scrolling=False)
