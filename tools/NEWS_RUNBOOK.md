# সময়রেখা — স্বয়ংক্রিয় খবরের খসড়া (প্রতি ২ ঘণ্টা)

এই নির্দেশনা নির্ধারিত (scheduled) সেশনের জন্য। লক্ষ্য: সর্বশেষ গুরুত্বপূর্ণ খবর খুঁজে ২-৪টা মৌলিক খসড়া ছবিসহ `drafts/`-এ পাঠানো। টেলিগ্রাম বট (@somoyrekha_review_bot) নিজেই খসড়া সম্পাদককে পাঠায়; সম্পাদক ✅ চাপলে প্রকাশ হয়। **কখনো সরাসরি `content/articles/`-এ লিখবে না।**

## পরিবেশ
- রিপো (মালিকের কম্পিউটার): `C:\Users\user\Projects\somoyrekha` — Desktop Commander (PowerShell) দিয়ে `git pull` / commit / push। commit: `git -c user.name="Somoyrekha" -c user.email="admin@somoyrekhabd.com" commit ...` (শেষে Co-Authored-By ও Claude-Session ট্রেলার)। push আপনাআপনি somoyrekha-official হিসেবে যায়।
- ফাইল আনা-নেওয়া: শুধু `C:\Users\user\Projects\ahm-website\_sr_tmp\` সংযুক্ত ফোল্ডার। কনটেইনার → কম্পিউটার: device_commit_files (ফাইলপ্রতি ≤২৫MB); কম্পিউটার → কনটেইনার: দরকারি ফাইল `_sr_tmp`-এ কপি করে device_stage_files। কপির আগে ৪ সেকেন্ড অপেক্ষা করে মাপ মিলিয়ে নাও।
- কম্পিউটারে ইন্টারনেট আছে, কনটেইনারের shell-এ নেই। ছবি নামাতে `tools\commons_image.ps1` চালাও।

## ধাপ
1. `git pull`। আগের খবরের শিরোনাম দেখো (`content/articles/*.md` শেষ ৪০টা আর `drafts/*.md`) — একই খবর আবার নয়।
2. সর্বশেষ খবর খোঁজো (WebFetch): https://www.thedailystar.net/news/bangladesh , https://bdnews24.com/ , দরকারে খেলা/আন্তর্জাতিক পাতা। গত ২-৩ ঘণ্টার, যাচাইযোগ্য, পাঠকের কাজে লাগে এমন ২-৪টা বাছো; বিভাগ মিশিয়ে।
3. প্রতিটা খবরের মূল প্রতিবেদন WebFetch করে তথ্য নাও। নিজের ভাষায় নতুন করে লেখো (হুবহু অনুবাদ/নকল নয়), নিরপেক্ষ, সংখ্যা বাংলায়, ১৫০-৩০০ শব্দ, প্রয়োজনে `## উপশিরোনাম`। অনিশ্চিত তথ্য বাদ দাও; দাবি হলে "দাবি করেছেন" লেখো। রাজনৈতিক খবরে কোনো পক্ষ নেবে না।
4. ছবি: **শুধু উইকিমিডিয়া কমন্সের বৈধ লাইসেন্সের ছবি** (Public domain, CC0, CC BY, CC BY-SA)। অন্য পত্রিকা/সংস্থার ছবি কখনো নয়। PID (Press Information Department) এর পাবলিক ডোমেইন ছবি বাংলাদেশের খবরে ভালো।
   - `powershell -ExecutionPolicy Bypass -File tools\commons_image.ps1 -Search "..."` → `_sr_tmp\img\cands.json` (প্রার্থী তালিকা)। পছন্দ হলে `-Title "File:..." -Key slug` → `_sr_tmp\img\slug.jpg` + `slug.json` (লাইসেন্স, শিল্পী)।
   - কনটেইনারে এনে নিজে দেখে নাও (Read)। **নারীর চেনা যায় এমন মুখ থাকলে** সেই ছবি এড়াও; না পারলে মুখগুলো Pillow দিয়ে ঝাপসা করো (`ImageFilter.GaussianBlur(radius≈ মুখের প্রস্থের ১/৪)`, বাক্স মুখের চেয়ে একটু বড়)।
   - ১৬:৯ কেটে ১৬০০×৯০০ JPEG (quality 84) → `media/news/YYYYMMDD-slug.jpg`।
   - ক্যাপশন বাংলায়; প্রতীকী/পুরোনো হলে "(ফাইল ছবি)" বা "(প্রতীকী ছবি)"। ক্রেডিট: `শিল্পী / উইকিমিডিয়া কমন্স (লাইসেন্স)`।
5. খসড়া ফাইল `drafts/YYYYMMDD-HHMMSS-<category>.md`:
```
---
title: …
summary: … (দুই লাইনের মধ্যে)
category: national|politics|economy|country|international|sports|entertainment|technology|education|health|law|environment|probash|religion|lifestyle|jobs|feature
tags: [..]
author: desk
location: ঢাকা
ai_assisted: true
created: 2026-12-03T10:05+06:00
image: /media/news/20261203-slug.jpg
image_alt: …
image_caption: …
image_credit: …
sources:
- {title: bdnews24.com, url: …}
---
লেখা…
```
   সবচেয়ে বড় খবরে `lead: true` দিতে পারো (দিনে ১-২ বার)। জরুরি হলে `breaking: true` না দিয়ে সম্পাদকের 🔴-এর জন্য রেখে দাও।
6. ছবি আর খসড়া tar করে `_sr_tmp`-এ পাঠাও → রিপোতে বের করো → `git add media/news drafts` → commit `খবরের খসড়া (সময়)` → push। মিনিটখানেকের মধ্যে বট টেলিগ্রামে পাঠাবে।
7. নতুন বলার মতো খবর না থাকলে কিছু পাঠাবে না। কম্পিউটার বন্ধ/সংযোগ না থাকলে কিছু না করে থেমে যাও।

## মনে রাখো
- সাইটের নাম সময়রেখা; সম্পাদক ও প্রকাশক আবু হুরাইরা। AH Marketing-এর নম্বর (০১৬৪৪…) খবরে কখনো নয়।
- মৃত্যু/দুর্ঘটনা/অপরাধে নিহত বা ভুক্তভোগীর ছবি, রক্তাক্ত বা ভয়ের ছবি নয়; শিশু ভুক্তভোগীর নাম-পরিচয় নয়।
- উদ্ধৃতি ছোট রাখো (১৫ শব্দের কম), একটা সূত্র থেকে একটার বেশি নয়।
