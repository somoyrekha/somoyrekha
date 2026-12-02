# প্রিন্টের PDF → AI (লেখা আউটলাইন করা, যাতে প্রেসে ফন্ট ছাড়াই খোলে), QR-এর AI, আর মাস্টার ফাইল
import glob, os, shutil, subprocess
import config


def outline(pdf, ai, tmpdir):
    n = int(subprocess.run(['qpdf', '--show-npages', pdf], capture_output=True, text=True, check=True).stdout)
    parts = []
    for i in range(1, n + 1):
        svg = os.path.join(tmpdir, f'_p{i}.svg'); one = os.path.join(tmpdir, f'_p{i}.pdf')
        subprocess.run(['pdftocairo', '-svg', '-f', str(i), '-l', str(i), pdf, svg], check=True)
        subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', one, svg], check=True)
        parts.append(one)
    subprocess.run(['qpdf', '--empty', '--pages', *parts, '--', ai], check=True)

def run(print_pdfs, qr_pdfs, kit, tmpdir):
    for pdf in print_pdfs:
        ai = os.path.join(config.kdir(kit, '06-', 'AI-'), os.path.basename(pdf)[:-4] + '.ai')
        outline(pdf, ai, tmpdir)
    for pdf in qr_pdfs:                      # QR-এর PDF-এ লেখা নেই, তাই হুবহু কপি
        shutil.copyfile(pdf, pdf[:-4] + '.ai')
    logos = glob.glob(os.path.join(config.kdir(kit, '01-'), '*', 'somoyrekha-all-logos.ai'))[0]
    pages = sorted(glob.glob(os.path.join(config.kdir(kit, '06-', 'AI-'), '*.ai')))
    master = [p for p in glob.glob(os.path.join(kit, '*.ai'))][0]
    subprocess.run(['qpdf', '--empty', '--pages', logos, *pages, '--', master], check=True)
