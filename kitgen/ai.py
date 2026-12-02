# প্রিন্টের PDF → AI (লেখা আউটলাইন করা, যাতে প্রেসে ফন্ট ছাড়াই খোলে), QR-এর AI, আর মাস্টার ফাইল
import glob, os, re, shutil, subprocess
import config


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} ব্যর্থ ({r.returncode}): {r.stderr.strip()[:800]}")
    return r.stdout

def outline(pdf, ai, tmpdir):
    n = int(re.search(r'Pages:\s+(\d+)', sh(['pdfinfo', pdf])).group(1))
    svgs = []
    for i in range(1, n + 1):
        svg = os.path.join(tmpdir, f'_p{i}.svg')
        sh(['pdftocairo', '-svg', '-f', str(i), '-l', str(i), pdf, svg])
        svgs.append(svg)
    tmp = os.path.join(tmpdir, '_out.pdf')
    sh(['rsvg-convert', '-f', 'pdf', '-o', tmp, *svgs])   # কয়েক পাতা একসাথে
    shutil.copyfile(tmp, ai)

def run(print_pdfs, qr_pdfs, kit, tmpdir):
    for pdf in print_pdfs:
        ai = os.path.join(config.kdir(kit, '06-', 'AI-'), os.path.basename(pdf)[:-4] + '.ai')
        outline(pdf, ai, tmpdir)
    for pdf in qr_pdfs:                      # QR-এর PDF-এ লেখা নেই, তাই হুবহু কপি
        shutil.copyfile(pdf, pdf[:-4] + '.ai')
    logos = glob.glob(os.path.join(config.kdir(kit, '01-'), '*', 'somoyrekha-all-logos.ai'))[0]
    pages = sorted(glob.glob(os.path.join(config.kdir(kit, '06-', 'AI-'), '*.ai')))
    master = [p for p in glob.glob(os.path.join(kit, '*.ai'))][0]
    tmp = os.path.join(tmpdir, '_master.pdf')
    sh(['pdfunite', logos, *pages, tmp])
    shutil.copyfile(tmp, master)
