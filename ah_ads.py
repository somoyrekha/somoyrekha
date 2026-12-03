"""AH Marketing-এর বিজ্ঞাপন — বিকাশ/নগদ ঘরানার: এক রঙের উজ্জ্বল পট, একটা বড় কথা, একটা ছবি, একটা বোতাম।
SVG-তে আঁকা, তাই যেকোনো মাপে ঝকঝকে; সাইটের বাংলা ফন্টেই লেখা। বড় জায়গায় অ্যানিমেশন, ছোটতে স্থির।"""
from urllib.parse import quote

WA = 'https://wa.me/8801644396203?text=' + quote('সময়রেখা থেকে বিজ্ঞাপন দেখে যোগাযোগ করছি')
IND, IND2, SKY, YEL, INK = '#4F46E5', '#6366F1', '#38BDF8', '#FACC15', '#1E1B4B'
PHONE = '01644-396203'


def _bubble(x, y, w, icon, text, d, size=15, anim=True):
    h = size * 2.4
    cls = f' class="ahb" style="animation-delay:{d}s"' if anim else ''
    return (f'<g{cls}><g transform="translate({x} {y})">'
            f'<rect width="{w}" height="{h}" rx="{h/2}" fill="#fff" filter="url(#ahsh)"/>'
            f'<circle cx="{h/2}" cy="{h/2}" r="{h*0.32}" fill="{icon[0]}"/>'
            f'<text x="{h/2}" y="{h/2 + size*0.36}" font-size="{size}" text-anchor="middle" fill="#fff" font-weight="700">{icon[1]}</text>'
            f'<text x="{h*0.95}" y="{h/2 + size*0.36}" font-size="{size}" fill="{INK}" font-weight="700">{text}</text></g></g>')


def _phone(x, y, s, anim=True):
    """হাতে ধরা ফোন: ফেসবুক-পেজের মতো পোস্ট আর বাড়তে থাকা বার চার্ট (s = মাপের গুণ)"""
    W, H = 150 * s, 290 * s
    bars = ''
    for i, (bh, c) in enumerate([(0.35, '#C7D2FE'), (0.55, '#A5B4FC'), (0.75, IND2), (1.0, IND)]):
        bx = 22 * s + i * 27 * s; full = 80 * s; hh = full * bh
        st = f'transform-origin:{bx}px {150*s+full}px' + (f';animation-delay:{0.2 + i*0.15:.2f}s' if anim else '')
        bars += f'<rect{" class=\"ahbar\"" if anim else ""} x="{bx}" y="{150*s + full - hh}" width="{18*s}" height="{hh}" rx="{3*s}" fill="{c}" style="{st}"/>'
    return (f'<g transform="translate({x} {y})">'
            f'<rect width="{W}" height="{H}" rx="{22*s}" fill="#312E81" stroke="{SKY}" stroke-opacity=".7" stroke-width="{2*s}"/>'
            f'<rect x="{7*s}" y="{7*s}" width="{W-14*s}" height="{H-14*s}" rx="{16*s}" fill="#fff"/>'
            f'<rect x="{W/2-20*s}" y="{12*s}" width="{40*s}" height="{6*s}" rx="{3*s}" fill="{INK}"/>'
            f'<circle cx="{26*s}" cy="{42*s}" r="{10*s}" fill="{IND}"/>'
            f'<rect x="{42*s}" y="{35*s}" width="{60*s}" height="{6*s}" rx="{3*s}" fill="#CBD5E1"/>'
            f'<rect x="{42*s}" y="{45*s}" width="{38*s}" height="{5*s}" rx="{2.5*s}" fill="#E2E8F0"/>'
            f'<rect x="{16*s}" y="{62*s}" width="{W-32*s}" height="{6*s}" rx="{3*s}" fill="#E2E8F0"/>'
            f'<rect x="{16*s}" y="{73*s}" width="{(W-32*s)*0.7}" height="{6*s}" rx="{3*s}" fill="#E2E8F0"/>'
            f'<rect x="{14*s}" y="{90*s}" width="{W-28*s}" height="{148*s}" rx="{8*s}" fill="#EEF2FF"/>'
            f'<path d="M{20*s} {140*s} L{55*s} {125*s} L{85*s} {130*s} L{125*s} {100*s}" stroke="{SKY}" stroke-width="{4*s}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="{125*s}" cy="{100*s}" r="{5*s}" fill="{SKY}"/>'
            f'{bars}'
            f'<rect x="{16*s}" y="{248*s}" width="{34*s}" height="{14*s}" rx="{7*s}" fill="#DBEAFE"/>'
            f'<rect x="{56*s}" y="{248*s}" width="{34*s}" height="{14*s}" rx="{7*s}" fill="#DBEAFE"/>'
            f'<rect x="{96*s}" y="{248*s}" width="{36*s}" height="{14*s}" rx="{7*s}" fill="{IND}"/>'
            f'</g>')


def _defs(uid):
    return (f'<defs><filter id="ahsh{uid}" x="-20%" y="-30%" width="140%" height="180%"><feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#1E1B4B" flood-opacity=".28"/></filter>'
            f'<clipPath id="ahc{uid}"><rect width="100%" height="100%" rx="8"/></clipPath></defs>')


def _logo(x, y, s, light=True):
    return (f'<image href="/assets/ads/ah-logo.svg" x="{x}" y="{y}" width="{s}" height="{s}"/>'
            f'<text x="{x + s*1.2}" y="{y + s*0.68}" font-size="{s*0.5}" font-weight="700" fill="#fff" '
            f'font-family="Poppins,system-ui,sans-serif" letter-spacing=".5">AH Marketing</text>')


def _cta(x, y, w, h, text, sub=None):
    t = f'<text x="{x + w/2}" y="{y + h*0.47 if sub else y + h*0.64}" font-size="{h*0.38 if sub else h*0.42}" text-anchor="middle" font-weight="700" fill="{INK}">{text}</text>'
    if sub: t += f'<text x="{x + w/2}" y="{y + h*0.82}" font-size="{h*0.26}" text-anchor="middle" fill="{INK}" font-weight="600" font-family="Poppins,system-ui,sans-serif" letter-spacing=".5">{sub}</text>'
    return f'<g class="ahcta"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{YEL}"/>{t}</g>'


def _bg(W, H, uid, cx, cy, r):
    """গাঢ় পট + বেগুনি/আকাশি আলোর আভা (সাদা খবরের পাতায় চোখে পড়ে)"""
    return (f'<defs><linearGradient id="ahg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1E1B4B"/><stop offset="1" stop-color="#0F172A"/></linearGradient>'
            f'<radialGradient id="ahr{uid}"><stop offset="0" stop-color="{IND}" stop-opacity=".85"/><stop offset="1" stop-color="{IND}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="ahs{uid}"><stop offset="0" stop-color="{SKY}" stop-opacity=".45"/><stop offset="1" stop-color="{SKY}" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#ahg{uid})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r*1.15}" fill="url(#ahr{uid})"/>'
            f'<circle cx="{cx + r*0.55}" cy="{cy - r*0.65}" r="{r*0.6}" fill="url(#ahs{uid})"/>')


import itertools
_N = itertools.count(1)

def svg(kind, anim):
    uid = f'{kind}{next(_N)}'   # প্রতিটি বিজ্ঞাপনের আলাদা id (লুকানো কপির id ধার করলে ছবি ভাঙে)
    if kind == 'billboard':      # ৯৭০×২৫০
        W, H = 970, 250
        body = (_bg(W, H, uid, 800, 210, 230) + _logo(40, 22, 32)
                + f'<text x="40" y="100" font-size="40" font-weight="700" fill="#fff">পেজে শুধু লাইক নয়, <tspan fill="{YEL}">আসুক আসল কাস্টমার</tspan></text>'
                + f'<text x="40" y="136" font-size="17" fill="#CBD5E1">ফেসবুক পেজ · বিজ্ঞাপন · ব্র্যান্ডিং · ওয়েবসাইট — সৎ ও হালাল মার্কেটিং</text>'
                + _phone(735, 26, 1.0, anim)
                + _bubble(560, 150, 190, ('#22C55E', '✓'), 'নতুন অর্ডার এসেছে', 0.6, 15, anim)
                + _bubble(600, 196, 170, (SKY, '✉'), 'নতুন মেসেজ ৩টি', 1.3, 15, anim)
                + _cta(40, 164, 230, 54, 'কল করুন', PHONE))
    elif kind == 'billboard_m':  # মোবাইলে ৩০০×২৫০
        W, H = 300, 250
        body = (_bg(W, H, uid, 250, 230, 150) + _logo(18, 16, 26)
                + f'<text x="18" y="84" font-size="25" font-weight="700" fill="#fff">পেজে শুধু লাইক নয়,</text>'
                + f'<text x="18" y="118" font-size="25" font-weight="700" fill="{YEL}">আসুক আসল কাস্টমার</text>'
                + _phone(200, 132, 0.55, anim)
                + _bubble(18, 140, 160, ('#22C55E', '✓'), 'নতুন অর্ডার এসেছে', 0.6, 13, anim)
                + _cta(18, 196, 160, 40, 'কল করুন', PHONE))
    elif kind == 'leaderboard':  # ৭২৮×৯০
        W, H = 728, 90
        body = (_bg(W, H, uid, 640, 110, 120) + f'<image href="/assets/ads/ah-logo.svg" x="16" y="17" width="56" height="56"/>'
                + f'<text x="86" y="44" font-size="25" font-weight="700" fill="#fff">পেজে আসুক <tspan fill="{YEL}">আসল কাস্টমার</tspan></text>'
                + f'<text x="86" y="70" font-size="14" fill="#CBD5E1">AH Marketing · ফেসবুক পেজ, বিজ্ঞাপন, ব্র্যান্ডিং</text>'
                + _bubble(388, 25, 170, ('#22C55E', '✓'), 'নতুন অর্ডার এসেছে', 0.6, 14, anim)
                + _cta(574, 20, 138, 50, 'কল করুন', PHONE))
    elif kind == 'leaderboard_m':  # মোবাইলে ৩২০×১০০
        W, H = 320, 100
        body = (_bg(W, H, uid, 290, 110, 90) + f'<image href="/assets/ads/ah-logo.svg" x="12" y="14" width="40" height="40"/>'
                + f'<text x="62" y="34" font-size="17" font-weight="700" fill="#fff">পেজে আসুক</text>'
                + f'<text x="62" y="56" font-size="17" font-weight="700" fill="{YEL}">আসল কাস্টমার</text>'
                + f'<text x="12" y="84" font-size="11.5" fill="#CBD5E1">AH Marketing · সৎ ও হালাল</text>'
                + _cta(196, 30, 112, 40, 'কল করুন', PHONE))
    elif kind == 'rect':         # ৩০০×২৫০ (স্থির)
        W, H = 300, 250
        body = (_bg(W, H, uid, 260, 240, 150) + _logo(18, 16, 26)
                + f'<text x="18" y="82" font-size="24" font-weight="700" fill="#fff">পেজে শুধু লাইক নয়,</text>'
                + f'<text x="18" y="114" font-size="24" font-weight="700" fill="{YEL}">আসুক আসল কাস্টমার</text>'
                + f'<text x="18" y="142" font-size="12.5" fill="#CBD5E1">ফেসবুক পেজ · বিজ্ঞাপন · ব্র্যান্ডিং</text>'
                + _phone(198, 150, 0.52, False)
                + _cta(18, 186, 160, 44, 'কল করুন', PHONE))
    else:                        # half ৩০০×৬০০
        W, H = 300, 600
        body = (_bg(W, H, uid, 150, 560, 230) + _logo(24, 26, 32)
                + f'<text x="24" y="122" font-size="33" font-weight="700" fill="#fff">পেজে শুধু</text>'
                + f'<text x="24" y="164" font-size="33" font-weight="700" fill="#fff">লাইক নয়,</text>'
                + f'<text x="24" y="206" font-size="33" font-weight="700" fill="{YEL}">আসুক আসল</text>'
                + f'<text x="24" y="248" font-size="33" font-weight="700" fill="{YEL}">কাস্টমার</text>'
                + f'<text x="24" y="282" font-size="14" fill="#CBD5E1">ফেসবুক পেজ · বিজ্ঞাপন · ব্র্যান্ডিং · ওয়েবসাইট</text>'
                + _phone(90, 300, 0.7, anim)
                + _bubble(18, 330, 170, ('#22C55E', '✓'), 'নতুন অর্ডার এসেছে', 0.6, 14, anim)
                + _bubble(120, 400, 160, (SKY, '✉'), 'নতুন মেসেজ ৩টি', 1.3, 14, anim)
                + _cta(40, 526, 220, 54, 'কল করুন', PHONE))
    body = body.replace('url(#ahsh)', f'url(#ahsh{uid})')
    return (f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="AH Marketing: পেজে শুধু লাইক নয়, আসুক আসল কাস্টমার। কল করুন {PHONE}" '
            f'font-family="UNB,\'Noto Sans Bengali\',sans-serif">{_defs(uid)}<g clip-path="url(#ahc{uid})">{body}</g></svg>')


def ah_ad(slot):
    anim = slot in ('billboard', 'half', 'leaderboard')
    inner = svg(slot, anim)
    if slot in ('billboard', 'leaderboard'):   # মোবাইলের জন্য আলাদা মাপ
        inner = f'<span class="ahm-d">{inner}</span><span class="ahm-m">{svg(slot + "_m", anim)}</span>'
    return f'<a class="ahm ahm-{slot}{" ahm-anim" if anim else ""}" href="{WA}" target="_blank" rel="sponsored noopener">{inner}</a>'


# ---------- সময়রেখার নিজের বিজ্ঞাপন ("এখানে বিজ্ঞাপন দিন") — একই মানের, নিজের রঙে ----------
NAVY, NAVY2, RED = '#0b2a4a', '#14385f', '#e63946'
SR_PHONE = '01760-657025'


def _sr_bg(W, H, uid, cx, cy, r):
    return (f'<defs><linearGradient id="srg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{NAVY2}"/><stop offset="1" stop-color="#061a30"/></linearGradient>'
            f'<radialGradient id="srr{uid}"><stop offset="0" stop-color="{RED}" stop-opacity=".55"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#srg{uid})"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#srr{uid})"/>')


def _sr_cta(x, y, w, h, text, sub=None):
    t = f'<text x="{x + w/2}" y="{y + h*0.47 if sub else y + h*0.64}" font-size="{h*0.36 if sub else h*0.42}" text-anchor="middle" font-weight="700" fill="#fff">{text}</text>'
    if sub: t += f'<text x="{x + w/2}" y="{y + h*0.82}" font-size="{h*0.26}" text-anchor="middle" fill="#fff" font-weight="600" font-family="Poppins,system-ui,sans-serif" letter-spacing=".5">{sub}</text>'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{RED}"/>{t}'


def _sr_logo(x, y, s):
    return (f'<image href="/favicon.svg" x="{x}" y="{y}" width="{s}" height="{s}"/>'
            f'<text x="{x + s*1.25}" y="{y + s*0.78}" font-size="{s*0.82}" font-weight="700" fill="#fff">সময়রেখা</text>')


def _news_stack(x, y, s):
    """ছোট খবরের কার্ডের স্তূপ — 'এখানে আপনার বিজ্ঞাপন' জায়গাটা লাল দাগে দেখানো"""
    w, h = 190 * s, 150 * s
    g = f'<g transform="translate({x} {y})">'
    g += f'<rect x="{14*s}" y="{-12*s}" width="{w}" height="{h}" rx="{10*s}" fill="#fff" opacity=".18"/>'
    g += f'<rect width="{w}" height="{h}" rx="{10*s}" fill="#fff"/>'
    g += f'<rect x="{12*s}" y="{12*s}" width="{w-24*s}" height="{10*s}" rx="{5*s}" fill="#CBD5E1"/>'
    g += f'<rect x="{12*s}" y="{28*s}" width="{(w-24*s)*0.6}" height="{8*s}" rx="{4*s}" fill="#E2E8F0"/>'
    g += f'<rect x="{12*s}" y="{48*s}" width="{w-24*s}" height="{62*s}" rx="{6*s}" fill="#FEF2F2" stroke="{RED}" stroke-width="{2*s}" stroke-dasharray="{6*s} {4*s}"/>'
    g += f'<text x="{w/2}" y="{84*s}" font-size="{14*s}" text-anchor="middle" font-weight="700" fill="{RED}">আপনার বিজ্ঞাপন</text>'
    g += f'<rect x="{12*s}" y="{120*s}" width="{w-24*s}" height="{8*s}" rx="{4*s}" fill="#E2E8F0"/>'
    g += f'<rect x="{12*s}" y="{134*s}" width="{(w-24*s)*0.7}" height="{8*s}" rx="{4*s}" fill="#E2E8F0"/>'
    return g + '</g>'


def house_svg(kind):
    uid = f'sr{kind}{next(_N)}'
    if kind == 'billboard':
        W, H = 970, 250
        body = (_sr_bg(W, H, uid, 820, 140, 260) + _sr_logo(40, 26, 34)
                + f'<text x="40" y="112" font-size="40" font-weight="700" fill="#fff">আপনার ব্যবসার কথা পৌঁছে দিন <tspan fill="#ffb4ba">পাঠকের কাছে</tspan></text>'
                + f'<text x="40" y="148" font-size="17" fill="#CBD5E1">সময়রেখায় বিজ্ঞাপন দিন — ব্যানার, পাশের বিজ্ঞাপন, স্পন্সর খবর</text>'
                + _sr_cta(40, 170, 250, 54, 'বিজ্ঞাপনের জন্য যোগাযোগ', SR_PHONE) + _news_stack(720, 55, 1.05))
    elif kind == 'billboard_m' or kind == 'rect':
        W, H = 300, 250
        body = (_sr_bg(W, H, uid, 260, 60, 170) + _sr_logo(18, 16, 24)
                + f'<text x="18" y="86" font-size="23" font-weight="700" fill="#fff">আপনার বিজ্ঞাপন</text>'
                + f'<text x="18" y="118" font-size="23" font-weight="700" fill="#ffb4ba">এখানে দিন</text>'
                + f'<text x="18" y="146" font-size="12.5" fill="#CBD5E1">সময়রেখার পাঠকের কাছে পৌঁছান</text>'
                + _news_stack(196, 132, 0.5) + _sr_cta(18, 188, 170, 46, 'যোগাযোগ করুন', SR_PHONE))
    elif kind == 'leaderboard':
        W, H = 728, 90
        body = (_sr_bg(W, H, uid, 600, 40, 160) + f'<image href="/favicon.svg" x="18" y="21" width="48" height="48"/>'
                + f'<text x="82" y="44" font-size="24" font-weight="700" fill="#fff">এখানে <tspan fill="#ffb4ba">আপনার বিজ্ঞাপন</tspan> দিন</text>'
                + f'<text x="82" y="70" font-size="14" fill="#CBD5E1">সময়রেখা · ব্যানার, পাশের বিজ্ঞাপন, স্পন্সর খবর</text>'
                + _sr_cta(530, 20, 182, 50, 'যোগাযোগ করুন', SR_PHONE))
    elif kind == 'leaderboard_m':
        W, H = 320, 100
        body = (_sr_bg(W, H, uid, 280, 30, 110) + f'<image href="/favicon.svg" x="12" y="14" width="36" height="36"/>'
                + f'<text x="58" y="32" font-size="16" font-weight="700" fill="#fff">এখানে আপনার</text>'
                + f'<text x="58" y="54" font-size="16" font-weight="700" fill="#ffb4ba">বিজ্ঞাপন দিন</text>'
                + f'<text x="12" y="84" font-size="11.5" fill="#CBD5E1">সময়রেখা</text>'
                + _sr_cta(178, 30, 130, 40, 'যোগাযোগ', SR_PHONE))
    else:  # half
        W, H = 300, 600
        body = (_sr_bg(W, H, uid, 150, 120, 240) + _sr_logo(24, 28, 30)
                + f'<text x="24" y="130" font-size="32" font-weight="700" fill="#fff">আপনার</text>'
                + f'<text x="24" y="172" font-size="32" font-weight="700" fill="#fff">ব্যবসার কথা</text>'
                + f'<text x="24" y="214" font-size="32" font-weight="700" fill="#ffb4ba">পাঠকের কাছে</text>'
                + f'<text x="24" y="250" font-size="14" fill="#CBD5E1">সময়রেখায় বিজ্ঞাপন দিন</text>'
                + _news_stack(55, 300, 1.0) + _sr_cta(30, 520, 240, 56, 'বিজ্ঞাপনের জন্য যোগাযোগ', SR_PHONE))
    return (f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="সময়রেখায় বিজ্ঞাপন দিন। যোগাযোগ {SR_PHONE}" '
            f'font-family="UNB,\'Noto Sans Bengali\',sans-serif"><g clip-path="inset(0 round 8px)">{body}</g></svg>')


def house_ad(slot):
    inner = house_svg(slot)
    if slot in ('billboard', 'leaderboard'):
        inner = f'<span class="ahm-d">{inner}</span><span class="ahm-m">{house_svg(slot + "_m")}</span>'
    return f'<a class="ahm ad-house ahm-{slot}" href="/advertise/" hidden>{inner}</a>'
