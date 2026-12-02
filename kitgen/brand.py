# সময়রেখা — ব্র্যান্ডের মূল জিনিস (রং, লোগো আঁকা)
NAVY="#0b2a4a"; RED="#e63946"; SKY="#2f80c9"; INK="#111827"; PAPER="#ffffff"; MIST="#f3f5f9"; GREY="#5a6577"
def clock(cx,cy,r,face,tick,hour,minute,hub,ring=None,anim=False,spin_m=6,spin_h=72,ring_w=None):
    o=f'transform-origin:{cx}px {cy}px;transform-box:view-box'
    am=f';animation:srspin {spin_m}s linear infinite' if anim else ''
    ah=f';animation:srspin {spin_h}s linear infinite' if anim else ''
    face_el = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{face}"/>' if face!='none' else ''
    ring_el = f'<circle cx="{cx}" cy="{cy}" r="{r-(ring_w or r*0.09)/2:.2f}" fill="none" stroke="{ring}" stroke-width="{ring_w or r*0.09:.2f}"/>' if ring else ''
    circ=2*3.14159265*r*0.78
    return (face_el+ring_el+
     f'<circle cx="{cx}" cy="{cy}" r="{r*0.78:.2f}" fill="none" stroke="{tick}" stroke-width="{r*0.08:.2f}" stroke-dasharray="{r*0.055:.2f} {circ/12-r*0.055:.2f}" transform="rotate(-1.5 {cx} {cy})"/>'
     f'<g class="hh" style="{o}{ah}"><line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-r*0.45:.2f}" stroke="{hour}" stroke-width="{r*0.16:.2f}" stroke-linecap="round" transform="rotate(-55 {cx} {cy})"/></g>'
     f'<g class="mh" style="{o}{am}"><line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-r*0.64:.2f}" stroke="{minute}" stroke-width="{r*0.16:.2f}" stroke-linecap="round" transform="rotate(60 {cx} {cy})"/></g>'
     f'<circle cx="{cx}" cy="{cy}" r="{r*0.14:.2f}" fill="{hub}"/>')
SCHEMES={
 'primary': dict(text=NAVY, face=NAVY, tick="#fff", hour=RED, minute="#fff", hub=RED, ring=None, tag=GREY),
 'reverse': dict(text="#fff", face="#fff", tick=NAVY, hour=RED, minute=NAVY, hub=RED, ring=None, tag="#c5d0e3"),
 'black':   dict(text="#000", face="#000", tick="#fff", hour="#fff", minute="#fff", hub="#fff", ring=None, tag="#000"),
 'white':   dict(text="#fff", face="none", tick="#fff", hour="#fff", minute="#fff", hub="#fff", ring="#fff", tag="#fff"),
}
def horizontal(scheme='primary', tag=False, anim=False):
    c=SCHEMES[scheme]; W=456; H=170 if tag else 112; base=90; cy=58; r=38; cx=231.6
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
       f'<text x="8" y="{base}" font-family="UNB" font-weight="700" font-size="100" fill="{c["text"]}">সময়</text>',
       clock(cx,cy,r,c['face'],c['tick'],c['hour'],c['minute'],c['hub'],c['ring'],anim),
       f'<text x="281.6" y="{base}" font-family="UNB" font-weight="700" font-size="100" fill="{c["text"]}">রেখা</text>']
    if tag: s.append(f'<text x="{W/2}" y="{base+58}" text-anchor="middle" font-family="UNB" font-size="24" fill="{c["tag"]}">সময়ের খবর, সময়মতো</text>')
    s.append('</svg>'); return W,H,"".join(s)
def stacked(scheme='primary', tag=True, anim=False):
    c=SCHEMES[scheme]; W=300; H=300 if tag else 262; r=62; cx=150; cy=76
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
       clock(cx,cy,r,c['face'],c['tick'],c['hour'],c['minute'],c['hub'],c['ring'],anim),
       f'<text x="{W/2}" y="228" text-anchor="middle" font-family="UNB" font-weight="700" font-size="76" fill="{c["text"]}">সময়রেখা</text>']
    if tag: s.append(f'<text x="{W/2}" y="276" text-anchor="middle" font-family="UNB" font-size="22" fill="{c["tag"]}">সময়ের খবর, সময়মতো</text>')
    s.append('</svg>'); return W,H,"".join(s)
def mark(scheme='primary', anim=False, size=150):
    c=SCHEMES[scheme]; r=size/2
    return size,size,f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">'+clock(r,r,r,c['face'],c['tick'],c['hour'],c['minute'],c['hub'],c['ring'],anim)+'</svg>'
def appicon(bg=NAVY, anim=False, rounded=True):
    s=150; rx=34 if rounded else 0
    return s,s,(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}" width="{s}" height="{s}"><rect width="{s}" height="{s}" rx="{rx}" fill="{bg}"/>'
      +clock(75,75,52,bg,"#fff",RED,"#fff",RED,"#fff",anim,ring_w=7)+'</svg>')
KEYFRAMES="@keyframes srspin{to{transform:rotate(360deg)}}"
def clock_svg(size, scheme='primary', ids=True):
    c=SCHEMES[scheme]; r=size/2
    svg=clock(r,r,r,c['face'],c['tick'],c['hour'],c['minute'],c['hub'],c['ring'])
    return f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="display:block;overflow:visible">{svg}</svg>'
