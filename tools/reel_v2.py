"""릴스·쇼츠 v2 엔진 (2026-12-16 확정: '간결형 19초')

규칙
- 장면 길이: 첫 장면 2.0초, 본문 3.5초(체크 3개 장면은 4.5초), 마지막 2.0초. 전체 18~20초.
- 장면 구성(이슈): ① 후킹(대상+숫자) ② 지금→바뀌면 + 상단 상태 띠 ③ "우리 집 해당될까?" 체크 2~3개
  ④ 내 돈 얼마(큰 숫자 팝) ⑤ 오늘 할 일 2가지 ⑥ 구독 + "그래서 우리 집은? → 처음부터"(루프)
- 장면마다 새 숫자 하나. 첫 장면 숫자·날짜를 다시 크게 쓰지 않는다. '바뀔 수 있어요' 등 주의 문구는 캡션으로.
- 첫 장면(①)은 0초 첫 프레임부터 모든 글이 한꺼번에 보인다(등장 애니메이션 없음, 2026-12-16 사용자 결정:
  릴스 썸네일·첫 화면이 완성된 장면이어야 함). render()가 첫 장면의 t0·anim을 자동으로 0·'none'으로 바꾼다.
- 둘째 장면부터는 요소가 약 1초 간격으로 하나씩 등장('up'), 핵심 숫자는 'pop'. 애니메이션 0.4초.
- 장면당 글 25자 안팎(작은 보조 글 제외), 본문 글자 46px 이상.
- 배경음: bgm.py make(..., kick_amp=0.16, end_fade=0.25), 템포 88, 전환음은 각 장면 시작, 최종 믹스 loudnorm I=-14.

사용: from reel_v2 import *  → SRC 설정 후 S(장면 목록) 만들고 render(S, out_mp4, frames_dir)
요소 = (RGBA 이미지, x 또는 C(가운데), y, 나타나는 시각(초), 'none'|'up'|'pop')
"""
from PIL import Image, ImageDraw, ImageFont
import subprocess, math
W,H,FPS=1080,1920,30
FD="/usr/share/fonts/opentype/noto/"
def F(w,s): return ImageFont.truetype(FD+f"NotoSansCJK-{w}.ttc",s,index=1)
BG,YEL,GRN,INK,SUB,NAVY,GRAY="#fffdf5","#ffd43b","#12b886","#1a1a1a","#666666","#1c2b4a","#eef0f2"
SRC=""  # 출처 한 줄: 사용 전에 reel_v2.SRC = "출처: ..." 로 설정
import os
logo=Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"logo.png")).convert("RGBA").resize((72,72))

def txt(t,f,fill,box=None,pad=(0,0),r=0,w=None,align="c",sp=14):
    lines=t.split("\n"); d0=ImageDraw.Draw(Image.new("RGBA",(1,1)))
    lw=max(d0.textlength(l,font=f) for l in lines); lh=f.size*1.25
    tw=int(w or lw+pad[0]*2); th=int(len(lines)*lh+(len(lines)-1)*sp*0+pad[1]*2)
    im=Image.new("RGBA",(tw,th),(0,0,0,0)); d=ImageDraw.Draw(im)
    if box: d.rounded_rectangle((0,0,tw-1,th-1),r,fill=box)
    y=pad[1]
    for l in lines:
        x=(tw-d.textlength(l,font=f))/2 if align=="c" else pad[0]
        d.text((x,y),l,font=f,fill=fill); y+=lh
    return im
def base():
    import reel_v2 as _m
    im=Image.new("RGBA",(W,H),BG); im.alpha_composite(logo,(80,150)); d=ImageDraw.Draw(im)
    d.text((170,186),"지원금 레이더",font=F("Black",44),fill=GRN,anchor="lm")
    s=txt(_m.SRC or " ",F("Regular",28),SUB); im.alpha_composite(s,((W-s.width)//2,1640))
    return im
def tag(t,bg=NAVY,fg=YEL): return txt(t,F("Bold",40),fg,box=bg,pad=(40,14),r=40)
def status_band(t):  # 장면 상단 작은 상태 띠
    return txt(t,F("Bold",38),"#ffffff",box=NAVY,pad=(36,12),r=36)

def ease(p): p=max(0,min(1,p)); return 1-(1-p)**3
def frame(scene,t):
    im=base()
    for img,x,y,t0,anim in scene:
        p=ease((t-t0)/0.4) if anim!='none' else 1
        if t<t0 and anim!='none': continue
        e=img
        if anim=='pop':
            s=0.6+0.4*p+0.08*math.sin(math.pi*p)
            e=img.resize((max(1,int(img.width*s)),max(1,int(img.height*s))),Image.LANCZOS)
            yy=y+(img.height-e.height)//2
        elif anim=='up': yy=y+int(40*(1-p))
        else: yy=y
        if p<1:
            a=e.getchannel("A").point(lambda v:int(v*p)); e=e.copy(); e.putalpha(a)
        xx=(W-e.width)//2 if x==C else x
        im.alpha_composite(e,(xx,yy))
    return im.convert("RGB")


C='c'
def render(S, out, frames_dir=None):
    """S = [(장면 길이, [요소...]), ...]. frames_dir가 있으면 장면별 마지막 프레임 s1.png.. 저장. 반환: 장면 끝 시각 목록"""
    import subprocess
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    cuts=[];T=0
    for i,(dur,sc) in enumerate(S):
        if i==0: sc=[(img,x,y,0,'none') for img,x,y,_t0,_a in sc]  # 첫 장면은 처음부터 전부 보이게
        n=round(dur*FPS)
        for k in range(n):
            fr=frame(sc,k/FPS); p.stdin.write(fr.tobytes())
            if frames_dir and k==n-1: fr.save(f"{frames_dir}/s{i+1}.png")
        T+=dur; cuts.append(round(T,2))
    p.stdin.close(); p.wait()
    return cuts

if __name__=="__main__":
    # 예시: 2026-12-16 이슈 '1인 1연금' (19초)
    import reel_v2
    reel_v2.SRC="출처: 국민연금공단 이사장 간담회(12.15) · 국민일보·이투데이 보도"
    S=[]
    C='c'
    S=[]
    # 1 hook
    S.append((2.0,[(tag("오늘의 이슈"),C,330,0,'none'),
     (txt("전업주부 등 386만 명",F("Black",88),INK),C,470,0,'none'),
     (txt("나도 국민연금\n따로 받나?",F("Black",120),"#ffffff",box=NAVY,pad=(50,20),r=0,w=980),C,640,0,'none'),
     (txt("'1인 1연금' 추진",F("Black",80),INK,box=YEL,pad=(30,8)),C,1080,0.3,'pop'),
     (txt("우리 집 해당되는지 확인 👇".replace(" 👇",""),F("Bold",56),GRN),C,1260,0.7,'up')]))
    # 2 what changes + status band
    S.append((3.5,[(status_band("논의 중 · 국민연금법 바뀌어야 시행"),C,330,0,'none'),
     (txt("지금",F("Bold",48),SUB),C,480,0,'none'),
     (txt("소득 없는 배우자는\n가입 '제외'",F("Black",70),INK,box=GRAY,pad=(40,26),r=36,w=900),C,560,0,'none'),
     (txt("▼",F("Black",60),GRN),C,860,1.0,'up'),
     (txt("바뀌면",F("Bold",48),GRN),C,950,1.1,'up'),
     (txt("소득 없어도 가입자로\n연금 자격 유지",F("Black",70),"#ffffff",box=GRN,pad=(40,26),r=36,w=900),C,1030,1.3,'pop')]))
    # 3 우리 집 해당?
    chk=[("배우자가 소득이 없다","전업주부 등"),("예전에 연금 낸 적 있다","386만 명 중 91.6%"),("낸 기간이 10년이 안 된다","10년 채워야 연금")]
    items=[(txt("우리 집 해당될까?",F("Black",84),INK),C,380,0,'none')]
    y=560
    for i,(a,b) in enumerate(chk):
        card=Image.new("RGBA",(920,200),(0,0,0,0)); d=ImageDraw.Draw(card)
        d.rounded_rectangle((0,0,919,199),36,fill=GRAY)
        d.rounded_rectangle((36,50,136,150),24,fill=GRN); d.text((86,100),"✓",font=F("Black",70),fill="#fff",anchor="mm")
        d.text((170,62),a,font=F("Black",54),fill=INK); d.text((172,132),b,font=F("Medium",40),fill=SUB)
        items.append((card,C,y,0.4+0.9*i,'up')); y+=230
    items.append((txt("3개 다 맞으면 끝까지 보세요",F("Black",56),NAVY,box=YEL,pad=(34,12)),C,1290,3.2,'pop'))
    S.append((4.5,items))
    # 4 지금 할 수 있는 것: 숫자 팝
    S.append((3.5,[(txt("법 바뀌기 전에도 지금 가능",F("Bold",54),GRN),C,400,0,'none'),
     (txt("임의가입",F("Black",96),INK),C,500,0,'none'),
     (txt("월 9만 6,230원",F("Black",128),NAVY),C,670,0.3,'pop'),
     (txt("부터 (2026년 4월 기준)",F("Medium",46),SUB),C,860,0.6,'up'),
     (txt("10년(120개월) 채우면\n평생 매달 연금",F("Black",66),INK,box=YEL,pad=(40,24),r=36,w=900),C,1010,1.3,'up')]))
    # 5 할 일 2단계
    st=[("1","'내 곁에 국민연금' 앱","배우자 가입 기간 확인"),("2","☎ 1355 상담","임의가입·추후납부 문의")]
    items=[(txt("오늘 할 일 2가지",F("Black",88),INK),C,400,0,'none')]
    y=600
    for i,(n,a,b) in enumerate(st):
        card=Image.new("RGBA",(920,240),(0,0,0,0)); d=ImageDraw.Draw(card)
        d.rounded_rectangle((0,0,919,239),36,fill=GRAY)
        d.ellipse((40,70,140,170),fill=NAVY); d.text((90,120),n,font=F("Black",60),fill=YEL,anchor="mm")
        d.text((175,58),a,font=F("Black",58),fill=INK); d.text((177,140),b,font=F("Medium",46),fill=SUB)
        items.append((card,C,y,0.3+1.1*i,'up')); y+=280
    items.append((txt("부부가 같이 보세요",F("Bold",52),GRN),C,1210,2.5,'up'))
    S.append((3.5,items))
    # 6 loop end
    S.append((2.0,[(txt("구독하면 매일 밤 9시\n내 돈 바뀌는 소식",F("Black",76),INK),C,520,0,'none'),
     (txt("구독하고 알림 받기",F("Black",60),"#ffffff",box=GRN,pad=(60,24),r=60),C,860,0,'none'),
     (txt("그래서 우리 집은? 👉 처음부터".replace(" 👉"," →"),F("Black",58),NAVY,box=YEL,pad=(34,12)),C,1100,0.5,'pop')]))
    print(render(S,"example_v2.mp4","."))
