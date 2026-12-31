"""redraw a rough picture with the local ComfyUI + Anima (nothing leaves this computer). start ComfyUI first, see references/image-generation.md
python anima.py rough.png prompt.txt out_prefix [--denoise .5] [--seeds 1 2 3]"""
import json,time,uuid,urllib.request as r,urllib.parse as q,io,os
from PIL import Image
U='http://127.0.0.1:8188'
NEG='worst quality, low quality, blurry, bad hands, child, nude, nsfw, text, watermark, multiple views'
def up(im,n):
    """hand a picture to ComfyUI's input folder through its own upload call"""
    b=io.BytesIO(); im.convert('RGB').save(b,'PNG'); k=uuid.uuid4().hex; h=f'--{k}\r\nContent-Disposition: form-data; name="image"; filename="{n}.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
    r.urlopen(r.Request(U+'/upload/image',h+b.getvalue()+f'\r\n--{k}--\r\n'.encode(),{'Content-Type':f'multipart/form-data; boundary={k}'})).read()
def gen(prompt,seeds,out,init=None,mask=None,denoise=1.,size=(832,1216),steps=10,upd=None):
    g={'1':('UNETLoader',dict(unet_name='anima-turbo-v1.2.safetensors',weight_dtype='default')),'2':('CLIPLoader',dict(clip_name='qwen_3_06b_base.safetensors',type='stable_diffusion',device='default')),
       '3':('VAELoader',dict(vae_name='qwen_image_vae.safetensors')),'4':('CLIPTextEncode',dict(clip=['2',0],text=prompt)),'5':('CLIPTextEncode',dict(clip=['2',0],text=NEG)),
       '8':('VAEDecode',dict(samples=['7',0],vae=['3',0])),'9':('SaveImage',dict(images=['8',0],filename_prefix='m2'))}
    if init is None: g['6']=('EmptyLatentImage',dict(width=size[0],height=size[1],batch_size=1))
    else:
        n=uuid.uuid4().hex; up(init,n); g['10']=('LoadImage',dict(image=f'{n}.png')); g['6']=('VAEEncode',dict(pixels=['10',0],vae=['3',0]))
        if mask is not None:
            up(mask,n+'m'); g['11']=('LoadImageMask',dict(image=f'{n}m.png',channel='red')); g['12']=('SetLatentNoiseMask',dict(samples=['6',0],mask=['11',0]))
    res=[]
    for s in seeds:
        g['7']=('KSampler',dict(model=['1',0],positive=['4',0],negative=['5',0],latent_image=['12' if '12' in g else '6',0],seed=s,steps=steps,cfg=1.,sampler_name='euler',scheduler='simple',denoise=denoise))
        b=json.dumps({'prompt':{k:dict(class_type=c,inputs=i) for k,(c,i) in g.items()}}).encode()
        try: p=json.load(r.urlopen(r.Request(U+'/prompt',b,{'Content-Type':'application/json'})))['prompt_id']
        except r.HTTPError as e: raise SystemExit(e.read().decode()[:800])
        while True:
            h=json.load(r.urlopen(f'{U}/history/{p}'))
            if p in h: break
            time.sleep(.5)
        if h[p]['status']['status_str']!='success': raise SystemExit(str(h[p]['status'])[:1500])
        i=h[p]['outputs']['9']['images'][0]; im=Image.open(io.BytesIO(r.urlopen(U+'/view?'+q.urlencode(i)).read())).convert('RGB')
        if out: im.save(f'{out}-{s}.png')
        res.append(im)
    return res
if __name__=='__main__':
    import argparse; p=argparse.ArgumentParser(); p.add_argument('rough'); p.add_argument('prompt'); p.add_argument('out'); p.add_argument('--denoise',type=float,default=.5); p.add_argument('--seeds',type=int,nargs='+',default=[1,2,3]); a=p.parse_args()
    gen(open(a.prompt,encoding='utf-8').read().strip(),a.seeds,a.out,Image.open(a.rough),denoise=a.denoise); print('wrote',*[f'{a.out}-{s}.png' for s in a.seeds])
