# প্রতিটা দৃশ্যের জন্য গল্প মিলিয়ে ৩ডি কার্টুন ছবি আঁকে (ফ্রি, কোনো অ্যাকাউন্ট লাগে না)।
# মডেল: FLUX.2 klein 4B (Apache-2.0), OpenVINO INT4 রূপ, CPU-তে চলে।
# কোনো ছবি না হলে ভিডিও আগের মতো রঙিন পটভূমিতে তৈরি হয়, তাই এখানে ব্যর্থ হলেও কাজ থামে না।
import json, os, sys, time, glob, hashlib

JOB = sys.argv[1] if len(sys.argv) > 1 else 'job.json'
PUB = 'public'
MODEL = os.environ.get('PIC_MODEL', 'rupeshs/flux2-klein-4b-int4-ov')
BUDGET = float(os.environ.get('PIC_BUDGET_MIN', '45')) * 60   # সব ছবির মোট সময়সীমা
STEPS = int(os.environ.get('PIC_STEPS', '4'))

# সব ভিডিওতে একই চেহারা: একই ধরনের লেখা আর একই seed
STYLE = ("3D animated cartoon still in the style of a modern family animated feature film, "
         "soft rounded shapes, big expressive eyes, warm cinematic lighting, vibrant but gentle colors, "
         "detailed background, Bangladeshi everyday setting. ")
RULES = (" Adults look like adults. Modest clothing. "
         "No text, no letters, no numbers, no logos, no signs with writing, no watermark.")
SKIP_KINDS = {'list', 'stat'}   # এই দৃশ্যে লেখাই মূল, ছবি লাগে না

def main():
    job = json.load(open(JOB, encoding='utf-8'))
    scenes = job.get('scenes') or []
    os.makedirs(PUB, exist_ok=True)
    for f in glob.glob(os.path.join(PUB, 'pic-*.jpg')):
        os.remove(f)
    todo = []
    for i, s in enumerate(scenes):
        desc = (s.get('pic') or s.get('asset_q') or '').strip()
        if not desc or s.get('kind') in SKIP_KINDS:
            continue
        todo.append((i, desc))
    if job.get('type') not in ('reel', 'promo') or not todo:
        print('pictures: nothing to draw'); return
    wide = job.get('format') == 'wide'
    w, h = (1024, 576) if wide else (576, 1024)

    from ovklein import OVFlux2KleinPipeline
    import torch
    t0 = time.time()
    pipe = OVFlux2KleinPipeline.from_pretrained(MODEL, ov_config={"CACHE_DIR": ""}, device="CPU")
    print('pictures: model ready in', round(time.time() - t0), 's', flush=True)
    seed = int(hashlib.md5(str(job.get('id', '')).encode()).hexdigest()[:6], 16)
    made = 0
    for n, (i, desc) in enumerate(todo):
        spent = time.time() - t0
        if made and spent + spent / made > BUDGET:
            print('pictures: time budget reached, rest stay plain'); break
        try:
            g = torch.Generator('cpu').manual_seed(seed)   # একই seed = একই আঁকার ধরন
            img = pipe(prompt=STYLE + desc + '.' + RULES, width=w, height=h,
                       num_inference_steps=STEPS, guidance_scale=1.0, generator=g).images[0]
            img.save(os.path.join(PUB, f'pic-{i}.jpg'), quality=90)
            made += 1
            print(f'pictures: scene {i} done', round(time.time() - t0), 's', flush=True)
        except Exception as e:
            print('pictures: scene', i, 'failed:', e, flush=True)
    print('pictures:', made, 'of', len(todo))

if __name__ == '__main__':
    try:
        main()
    except Exception as e:   # ছবি না হলেও ভিডিও হবে
        print('pictures: skipped:', e)
