"""টেলিগ্রাম লিসেনার: প্রায় ৬ ঘণ্টা ধরে টেলিগ্রামের চাপ (✅ 🔴 ❌) আর নতুন খসড়া দেখে।
চাপ পড়ার কয়েক সেকেন্ডের মধ্যে খবর প্রকাশ/বাতিল হয়, তারপর সাইট নতুন করে বানানো শুরু হয়।
GitHub-এর নির্ধারিত সময়ের (cron) কাজ প্রায়ই দেরি করে বা বাদ পড়ে, তাই এই ব্যবস্থা।
"""
import os, subprocess, sys, time

END = time.time() + int(os.environ.get('LISTEN_SECONDS', '20400'))  # ৫ ঘণ্টা ৪০ মিনিট


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True)


def main():
    fails = 0
    while time.time() < END:
        sh('git', 'pull', '-q', '--rebase')
        r = subprocess.run([sys.executable, 'tools/telegram_review.py'], capture_output=True, text=True,
                           env={**os.environ, 'TG_POLL': '50', 'GITHUB_OUTPUT': ''})
        if r.stdout.strip(): print(r.stdout.strip()[-400:], flush=True)
        if r.returncode:
            print(r.stderr.strip()[-800:], flush=True)
            fails += 1
            time.sleep(min(300, 15 * fails))
            continue
        fails = 0
        changed = 'changed = True' in r.stdout
        sh('git', 'add', '-A')
        if sh('git', 'diff', '--cached', '--quiet').returncode:
            sh('git', 'commit', '-q', '-m', 'প্রকাশ/রিভিউ (টেলিগ্রাম)')
            for _ in range(4):
                if sh('git', 'push', '-q').returncode == 0: break
                sh('git', 'pull', '-q', '--rebase')
                time.sleep(3)
            if changed:
                p = sh('gh', 'workflow', 'run', 'publish.yml', '--ref', 'main')
                print('সাইট বানানো শুরু' if p.returncode == 0 else p.stderr, flush=True)


if __name__ == '__main__':
    main()
