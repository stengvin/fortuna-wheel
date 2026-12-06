import math, secrets, tkinter as tk, wave, struct, tempfile, os, ctypes, time, sys, json
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageChops
try:
    import winsound
except ImportError:
    winsound = None

BG="#11131b"; PANEL="#191c27"; CARD="#202431"; TXT="#f3f5fb"; MUTED="#9098aa"; ACCENT="#a88bff"
PALETTE=["#8b5cf6","#21a6a0","#f39b45","#e45c78","#4978e8","#ca9d35","#37a977","#d870a9"]

class RoundedButton(tk.Canvas):
 def __init__(self,parent,text,command,primary=False,small=False):
    self.primary=primary; self.small=small; self.text=text; self.command=command; self.enabled=True; self.hover=False; self.pressed=False; self.bg=parent.cget("bg")
    super().__init__(parent,width=164 if not small else 132,height=44 if not small else 38,bg=self.bg,highlightthickness=0,bd=0,relief="flat",takefocus=0,cursor="hand2")
    self.bind("<Configure>",lambda e:self.paint()); self.bind("<Enter>",self.enter); self.bind("<Leave>",self.leave); self.bind("<Button-1>",self.press); self.bind("<ButtonRelease-1>",self.release); self.paint()
 def paint(self):
    w=max(100,self.winfo_width()); h=max(34,self.winfo_height()); s=3
    fill=("#9272f0" if self.pressed else "#b59cff" if self.hover else ACCENT) if self.primary else ("#a88bff" if self.pressed else "#34394b" if self.hover else CARD)
    fg="#171323" if self.primary else ("#171323" if self.pressed else TXT)
    if not self.enabled: fill="#292d39"; fg="#777f91"
    im=Image.new("RGB",(w*s,h*s),self.bg); d=ImageDraw.Draw(im); d.rounded_rectangle((1,1,w*s-2,h*s-2),radius=12*s,fill=fill)
    try: font=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",(12 if self.small else 13)*s)
    except OSError: font=ImageFont.load_default()
    d.text((w*s/2,h*s/2),self.text,font=font,fill=fg,anchor="mm")
    # Paint at 3x for smooth corners, then shrink to the actual widget size.
    im=im.resize((w,h),Image.Resampling.LANCZOS)
    self.photo=ImageTk.PhotoImage(im); self.delete("all"); self.create_image(0,0,anchor="nw",image=self.photo)
 def enter(self,_): self.hover=True; self.paint()
 def leave(self,_): self.hover=False; self.pressed=False; self.paint()
 def press(self,_):
    if self.enabled: self.pressed=True; self.paint()
 def release(self,event):
    was=self.pressed; self.pressed=False; self.paint()
    if was and self.enabled and 0<=event.x<=self.winfo_width() and 0<=event.y<=self.winfo_height(): self.command()
 def config(self,cnf=None,**kw):
    if "state" in kw: self.enabled=(kw.pop("state")!="disabled")
    if "text" in kw: self.text=kw.pop("text")
    if kw: super().config(cnf,**kw)
    self.paint()
 configure=config

def make_tick():
    """Reproduce the reference wheel's 950 Hz square-wave tick (35 ms)."""
    path=os.path.join(tempfile.gettempdir(),"fortuna_reference_tick.wav")
    rate=22050; duration=.035; frames=[]
    for i in range(round(rate*duration)):
        t=i/rate
        if t<.004: env=.0001*(.05/.0001)**(t/.004)
        else: env=.05*(.0001/.05)**((t-.004)/(duration-.004))
        v=(1 if math.sin(2*math.pi*950*t)>=0 else -1)*env
        frames.append(struct.pack("<h",int(v*32767)))
    with wave.open(path,"wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(b"".join(frames))
    return path

def make_result_sound():
    """Two rising sine tones used by the reference after a result is picked."""
    path=os.path.join(tempfile.gettempdir(),"fortuna_reference_result.wav")
    rate=22050; duration=.42; frames=[]
    for i in range(round(rate*duration)):
        t=i/rate; value=0.0
        for freq,start,length in ((660,0,.18),(880,.14,.28)):
            local=t-start
            if 0<=local<length:
                if local<.004: env=.0001*(.06/.0001)**(local/.004)
                else: env=.06*(.0001/.06)**((local-.004)/(length-.004))
                value+=math.sin(2*math.pi*freq*local)*env
        frames.append(struct.pack("<h",int(max(-1,min(1,value))*32767)))
    with wave.open(path,"wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(b"".join(frames))
    return path

class App:
 def __init__(self,r):
    self.r=r; r.title("Fortuna · колесо выбора"); r.geometry("1280x900"); r.minsize(980,720); r.configure(bg=BG)
    icon=os.path.join(getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__))),"fortuna.ico")
    if not os.path.exists(icon): icon=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","work","fortuna.ico"))
    if os.path.exists(icon):
      try:
        r.iconbitmap(icon)
        self.window_icon=ImageTk.PhotoImage(Image.open(icon).convert("RGBA").resize((64,64),Image.Resampling.LANCZOS))
        r.iconphoto(True,self.window_icon)
      except tk.TclError: pass
    self.items=["Пицца","Суши","Бургеры","Шаурма","Плов"]
    settings={}
    appdata=os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"),"AppData","Roaming")
    self.state_file=os.path.join(appdata,"FortunaWheel","list.json")
    try:
      with open(self.state_file,"r",encoding="utf-8") as f:
        saved=json.load(f)
      if isinstance(saved,list): self.items=[str(x).strip() for x in saved if str(x).strip()]
      elif isinstance(saved,dict):
        values=saved.get("items")
        if isinstance(values,list): self.items=[str(x).strip() for x in values if str(x).strip()]
        settings=saved.get("settings",{}) if isinstance(saved.get("settings",{}),dict) else {}
    except (OSError,ValueError,TypeError): pass
    self.removed=[]; self.angle=0; self.spinning=False; self.last_sector=None; self.history=[]; self.action_undo=[]; self.tickfile=make_tick(); self.resultfile=make_result_sound()
    self.voice_api=None; self.voice_open=False; self.voice_alias="fortuna_voice"
    try:
      self.voice_api=ctypes.windll.winmm.mciSendStringW
      self.voice_api.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint,ctypes.c_void_p]
      self.voice_api.restype=ctypes.c_uint
      root=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
      voice=os.path.abspath(os.path.join(root,"tusk_victory.mp3"))
      self.voice_open=self.voice_api(f'open "{voice}" type mpegvideo alias {self.voice_alias}',None,0,None)==0
    except Exception:
      self.voice_api=None; self.voice_open=False
    self.pointer_base=self.make_pointer(); self.pointer_photo=None; self.pointer_kick_at=0; self.pointer_direction=1
    try:
      ctypes.windll.winmm.timeBeginPeriod(1); self.timer_resolution=True
      hdc=ctypes.windll.user32.GetDC(0); hz=ctypes.windll.gdi32.GetDeviceCaps(hdc,116); ctypes.windll.user32.ReleaseDC(0,hdc)
      hz=max(60,min(360,int(hz) if hz>1 else 60)); self.frame_period=(2/hz) if hz>=120 else (1/hz)
    except Exception: self.timer_resolution=False; self.frame_period=1/60
    r.bind_all("<Control-KeyPress>",self.shortcut_dispatch)
    self.remove=tk.BooleanVar(value=bool(settings.get("remove_picked",False))); self.sound=tk.BooleanVar(value=bool(settings.get("click_sound",True))); self.build(); self.sync(); r.protocol("WM_DELETE_WINDOW",self.close)
 def close(self):
    if self.voice_api and self.voice_open:
      try: self.voice_api(f"stop {self.voice_alias}",None,0,None); self.voice_api(f"close {self.voice_alias}",None,0,None)
      except Exception: pass
    if getattr(self,"timer_resolution",False):
      try: ctypes.windll.winmm.timeEndPeriod(1)
      except Exception: pass
    self.r.destroy()
 def play_result(self):
    if winsound:
      try: winsound.PlaySound(self.resultfile,winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
      except Exception: pass
 def play_victory(self):
    if self.voice_api and self.voice_open:
      try:
        self.voice_api(f"stop {self.voice_alias}",None,0,None)
        self.voice_api(f"play {self.voice_alias} from 0",None,0,None)
      except Exception: pass
 def make_pointer(self):
    # Draw oversized, then downsample once for a clean, antialiased pointer.
    s=3; im=Image.new("RGBA",(126*s,156*s),(0,0,0,0)); d=ImageDraw.Draw(im)
    sc=lambda xy: tuple(int(v*s) for v in xy)
    d.rounded_rectangle(sc((20,7,106,81)),radius=29*s,fill="#292538")
    d.polygon([sc(p) for p in ((21,53),(105,53),(63,144))],fill="#292538")
    d.rounded_rectangle(sc((15,2,101,76)),radius=29*s,fill="#f5f2ff",outline="#4c3a78",width=3*s)
    d.polygon([sc(p) for p in ((16,48),(100,48),(58,139))],fill="#f5f2ff",outline="#4c3a78",width=2*s)
    d.rounded_rectangle(sc((22,9,94,68)),radius=22*s,fill=ACCENT)
    d.polygon([sc(p) for p in ((23,45),(93,45),(58,119))],fill=ACCENT)
    d.ellipse(sc((41,21,76,48)),fill="#d9ccff",outline="#ffffff",width=2*s)
    return im.resize((48,60),Image.Resampling.LANCZOS)
 def build(self):
    top=tk.Frame(self.r,bg=BG); top.pack(fill="x",padx=34,pady=(24,18))
    tk.Label(top,text="FORTUNA",font=("Segoe UI",10,"bold"),fg=ACCENT,bg=BG).pack(anchor="w")
    tk.Label(top,text="Колесо выбора",font=("Segoe UI",28,"bold"),fg=TXT,bg=BG).pack(anchor="w",pady=(4,0))
    tk.Label(top,text="Соберите варианты. Пусть случай решит.",font=("Segoe UI",11),fg=MUTED,bg=BG).pack(anchor="w",pady=(2,0))
    body=tk.Frame(self.r,bg=BG); body.pack(fill="both",expand=True,padx=28,pady=(0,26))
    left=tk.Frame(body,bg=PANEL,width=320); left.pack(side="left",fill="y",padx=(0,18)); left.pack_propagate(False)
    self.label(left,"ВАШ СПИСОК",12,ACCENT,True).pack(anchor="w",padx=20,pady=(20,10))
    self.text_surface=self.rounded_surface(left,CARD,height=238,radius=13); self.text_surface.pack(fill="x",padx=16)
    self.text=tk.Text(self.text_surface,bg=CARD,fg=TXT,insertbackground=TXT,selectbackground="#4d426b",relief="flat",font=("Segoe UI",12),padx=12,pady=10,wrap="word",height=11,undo=True,maxundo=-1); self.embed_surface(self.text_surface,self.text,inset=9); self.text.insert("1.0","\n".join(self.items)); self.text.bind("<KeyRelease>",lambda e:self.sync())
    tags=list(self.text.bindtags()); tags.insert(1,tags.pop(tags.index("all"))); self.text.bindtags(tuple(tags))
    self.count=self.label(left,"",10,MUTED); self.count.pack(anchor="w",padx=20,pady=10)
    row=tk.Frame(left,bg=PANEL); row.pack(fill="x",padx=16)
    self.btn(row,"Убрать повторы",self.dedupe).pack(side="left",expand=True,fill="x",padx=(0,5)); self.btn(row,"Очистить",self.clear).pack(side="left",expand=True,fill="x")
    self.checkbox(left,"Убирать выпавший вариант",self.remove,self.sync).pack(anchor="w",padx=13,pady=(18,1))
    self.restore=self.btn(left,"Вернуть выпавшие",self.undo); self.restore.pack(fill="x",padx=16,pady=4); self.restore.configure(state="disabled")
    self.checkbox(left,"Звук щелчков",self.sound,self.settings_changed).pack(anchor="w",padx=13,pady=3)
    right=tk.Frame(body,bg=PANEL); right.pack(side="left",fill="both",expand=True)
    self.canvas=tk.Canvas(right,bg=PANEL,highlightthickness=0); self.canvas.pack(fill="both",expand=True,padx=10,pady=12); self.canvas.bind("<Configure>",lambda e:self.draw())
    self.spinbtn=self.btn(right,"КРУТИТЬ",self.spin,primary=True); self.spinbtn.pack(pady=(0,12))
    result_surface=self.rounded_surface(right,CARD,height=72,radius=14); result_surface.pack(fill="x",padx=26,pady=(0,8))
    self.result=tk.Label(result_surface,text="Результат появится здесь",bg=CARD,fg=MUTED,font=("Segoe UI",14,"bold"),pady=10); self.embed_surface(result_surface,self.result,inset=7)
    hist=tk.Frame(right,bg=PANEL); hist.pack(fill="x",padx=26,pady=(0,14))
    self.label(hist,"ИСТОРИЯ",10,MUTED,True).pack(anchor="w",pady=(3,5))
    hist_surface=self.rounded_surface(hist,CARD,height=92,radius=12); hist_surface.pack(fill="x")
    self.history_box=tk.Listbox(hist_surface,bg=CARD,fg=TXT,relief="flat",font=("Segoe UI",10),height=4,highlightthickness=0,selectbackground="#34394a"); self.embed_surface(hist_surface,self.history_box,inset=7)
 def rounded_surface(self,parent,color,height=0,radius=12):
    bg=parent.cget("bg"); surface=tk.Canvas(parent,bg=bg,highlightthickness=0,bd=0,height=height)
    def paint(event):
      w=max(1,event.width); h=max(1,event.height); scale=2
      im=Image.new("RGB",(w*scale,h*scale),bg); d=ImageDraw.Draw(im); d.rounded_rectangle((0,0,w*scale-1,h*scale-1),radius=radius*scale,fill=color)
      surface.photo=ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS))
      if getattr(surface,"background_id",None): surface.itemconfig(surface.background_id,image=surface.photo)
      else: surface.background_id=surface.create_image(0,0,anchor="nw",image=surface.photo)
      surface.tag_lower(surface.background_id)
      if getattr(surface,"inner_id",None): surface.itemconfigure(surface.inner_id,width=max(1,w-2*surface.inset),height=max(1,h-2*surface.inset))
    surface.bind("<Configure>",paint); return surface
 def embed_surface(self,surface,widget,inset=8):
    surface.inset=inset; surface.inner_id=surface.create_window(inset,inset,anchor="nw",window=widget,width=100,height=max(1,surface.winfo_reqheight()-2*inset))
    surface.bind("<Configure>",lambda e:surface.itemconfigure(surface.inner_id,width=max(1,e.width-2*inset),height=max(1,e.height-2*inset)),add="+")
 def label(self,p,t,s,c,b=False): return tk.Label(p,text=t,font=("Segoe UI",s,"bold" if b else "normal"),fg=c,bg=p.cget("bg"))
 def btn(self,p,t,cmd,small=False,primary=False): return RoundedButton(p,t,cmd,primary=primary,small=small)
 def checkbox(self,p,label,var,command):
    box=tk.Canvas(p,width=310,height=38,bg=PANEL,highlightthickness=0,cursor="hand2")
    def paint():
      scale=3; im=Image.new("RGB",(930,114),PANEL); d=ImageDraw.Draw(im); col=ACCENT if var.get() else "#3a4050"
      d.rounded_rectangle((3,15,81,93),radius=22,fill=col)
      if var.get(): d.line([(22,55),(36,69),(63,38)],fill="#171323",width=9,joint="curve")
      try: font=ImageFont.truetype("segoeui.ttf",33)
      except OSError: font=ImageFont.load_default()
      d.text((112,57),label,font=font,fill=TXT,anchor="lm")
      im=im.resize((310,38),Image.Resampling.LANCZOS); box.photo=ImageTk.PhotoImage(im); box.delete("all"); box.create_image(0,0,anchor="nw",image=box.photo)
    def toggle(_=None): var.set(not var.get()); paint(); command()
    box.bind("<Button-1>",toggle); var.trace_add("write",lambda *_:paint()); paint(); return box
 def shortcut_undo(self,event=None):
    if self.action_undo: self.undo_action(); return "break"
    try: self.text.edit_undo(); self.sync()
    except tk.TclError: pass
    return "break"
 def shortcut_redo(self,event=None):
    try: self.text.edit_redo(); self.sync()
    except tk.TclError: pass
    return "break"
 def shortcut_dispatch(self,event):
    # Handle Ctrl shortcuts explicitly: the custom bindtag order and Tk's
    # default Text class bindings otherwise make clipboard keys inconsistent.
    if event.widget is not self.text:return None
    key={65:"a",67:"c",86:"v",88:"x",89:"y",90:"z"}.get(getattr(event,"keycode",0),event.keysym.lower())
    if key=="a":
      self.text.tag_add("sel","1.0","end-1c"); self.text.mark_set("insert","end-1c"); self.text.see("insert"); return "break"
    if key=="c":return self.shortcut_copy(event)
    if key=="x":return self.shortcut_cut(event)
    if key=="v":return self.shortcut_paste(event)
    if key=="z":return self.shortcut_undo(event)
    if key=="y":return self.shortcut_redo(event)
    return None
 def shortcut_copy(self,event=None):
    try: value=self.text.get("sel.first","sel.last")
    except tk.TclError:return "break"
    self.r.clipboard_clear(); self.r.clipboard_append(value); return "break"
 def shortcut_cut(self,event=None):
    try:
      value=self.text.get("sel.first","sel.last")
      self.r.clipboard_clear(); self.r.clipboard_append(value)
      self.text.edit_separator(); self.text.delete("sel.first","sel.last"); self.text.edit_separator(); self.sync()
    except tk.TclError:pass
    return "break"
 def shortcut_paste(self,event=None):
    try:value=self.r.clipboard_get()
    except tk.TclError:return "break"
    try:
      self.text.edit_separator()
      try:self.text.delete("sel.first","sel.last")
      except tk.TclError:pass
      self.text.insert("insert",value); self.text.edit_separator(); self.sync()
    except tk.TclError:pass
    return "break"
 def save_action(self): self.action_undo.append((self.text.get("1.0","end-1c"),list(self.removed))); self.action_undo=self.action_undo[-100:]
 def undo_action(self):
    if not self.action_undo:return
    text,removed=self.action_undo.pop(); self.removed=removed; self.text.delete("1.0","end"); self.text.insert("1.0",text); self.restore.config(state="normal" if self.removed else "disabled"); self.sync()
 def sync(self):
    if not hasattr(self,"text"): return
    self.items=[x.strip() for x in self.text.get("1.0","end-1c").splitlines() if x.strip()]; self.save_items(); self.count.config(text=f"{len(self.items)} вариантов в колесе"); self.spinbtn.config(state="normal" if len(self.items)>1 and not self.spinning else "disabled",text="КРУТИТЬ" if len(self.items)>1 else "Добавьте ещё вариант"); self.draw()
 def settings_changed(self):
    self.save_items()
 def save_items(self):
    try:
      os.makedirs(os.path.dirname(self.state_file),exist_ok=True)
      tmp=self.state_file+".tmp"
      state={"items":self.items,"settings":{"remove_picked":bool(self.remove.get()),"click_sound":bool(self.sound.get())}}
      with open(tmp,"w",encoding="utf-8") as f: json.dump(state,f,ensure_ascii=False,indent=2)
      os.replace(tmp,self.state_file)
    except OSError: pass
 def set_items(self,v): self.text.delete("1.0","end"); self.text.insert("1.0",v); self.removed=[]; self.restore.config(state="disabled"); self.sync()
 def clear(self): self.save_action(); self.set_items(""); self.result.config(text="Результат появится здесь")
 def dedupe(self):
    self.save_action(); seen=set(); a=[]
    for x in self.text.get("1.0","end-1c").splitlines():
      if x.strip() and x.strip().casefold() not in seen: seen.add(x.strip().casefold()); a.append(x.strip())
    self.set_items("\n".join(a))
 def undo(self):
    if self.removed: self.save_action(); self.set_items("\n".join(self.items+self.removed)); self.removed=[]
 def draw(self):
    if not hasattr(self,"canvas"): return
    c=self.canvas; w=max(c.winfo_width(),280); h=max(c.winfo_height(),280); d=max(180,min(w,h)-58); scale=2; key=(tuple(self.items),d)
    if getattr(self,"wheel_cache_key",None)!=key:
      size=d*scale; cx=cy=size/2; R=size/2-5*scale; base=Image.new("RGB",(size,size),PANEL); dr=ImageDraw.Draw(base)
      dr.ellipse((cx-R-7*scale,cy-R-7*scale,cx+R+7*scale,cy+R+7*scale),fill="#292538")
      if len(self.items)<2:
        dr.ellipse((cx-R,cy-R,cx+R,cy+R),fill="#293343",outline="#3b465b",width=3*scale)
        try: f=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",15*scale)
        except OSError: f=ImageFont.load_default()
        dr.multiline_text((cx,cy),"Добавьте минимум\nдва варианта" if self.items else "Добавьте варианты",fill="#d6dced",font=f,anchor="mm",align="center",spacing=5*scale)
      else:
        n=len(self.items); step=360/n; bounds=(cx-R,cy-R,cx+R,cy+R)
        for i,name in enumerate(self.items):
          start=90-i*step; end=start-step
          dr.pieslice(bounds,-start,-end,fill=PALETTE[i%len(PALETTE)],outline="#f6f7fb",width=2*scale)
          mid=(start+end)/2; theta=math.radians(mid); radius=R*.57; tx=cx+math.cos(theta)*radius; ty=cy-math.sin(theta)*radius
          max_cross=2*radius*math.sin(math.radians(step/2))*.72
          px=max(8,min(24,int(d/21),int(max_cross/1.35)))*scale
          try: f=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",px)
          except OSError: f=ImageFont.load_default()
          txt=name[:32]; radial_limit=max(22,R*.76)
          while f.getlength(txt)>radial_limit and px>8*scale:
            px-=scale
            try: f=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",px)
            except OSError: break
          while f.getlength(txt)>radial_limit and len(txt)>3: txt=txt[:-2]+"…"
          bb=f.getbbox(txt); tw=max(1,bb[2]-bb[0]+8*scale); th=max(1,bb[3]-bb[1]+8*scale)
          layer=Image.new("RGBA",(tw,th),(0,0,0,0)); ImageDraw.Draw(layer).text((tw/2,th/2),txt,font=f,fill="white",anchor="mm")
          rot=mid
          while rot>90: rot-=180
          while rot<-90: rot+=180
          layer=layer.rotate(rot,resample=Image.Resampling.BICUBIC,expand=True)
          lx=int(tx-layer.width/2); ly=int(ty-layer.height/2)
          mask=Image.new("L",(size,size),0); ImageDraw.Draw(mask).pieslice(bounds,-start,-end,fill=255)
          crop=mask.crop((lx,ly,lx+layer.width,ly+layer.height)); alpha=ImageChops.multiply(layer.getchannel("A"),crop); base.paste(layer,(lx,ly),alpha)
        ImageDraw.Draw(base).ellipse((cx-21*scale,cy-21*scale,cx+21*scale,cy+21*scale),fill="#f7f5ff",outline="#45405b",width=4*scale)
      self.wheel_cache_key=key; self.wheel_anim_base=base
      self.wheel_base=base.resize((d,d),Image.Resampling.LANCZOS)
    # Keep one high-quality wheel image cached and transform only at display size.
    # Rotating the 2x source and scaling it on every frame caused frame drops.
    resample=Image.Resampling.BILINEAR if self.spinning else Image.Resampling.BICUBIC
    im=self.wheel_base.rotate(-self.angle,resample=resample,fillcolor=PANEL)
    self.wheel_photo=ImageTk.PhotoImage(im); pos=(w/2,h/2+20)
    if getattr(self,"wheel_image_id",None): c.coords(self.wheel_image_id,*pos); c.itemconfig(self.wheel_image_id,image=self.wheel_photo)
    else:
      self.wheel_image_id=c.create_image(*pos,image=self.wheel_photo)
      self.pointer_id=c.create_image(w/2-24,h/2+20-d/2-31,image=self.pointer_photo,anchor="nw")
    now=time.perf_counter(); kick=self.pointer_direction*24*math.exp(-max(0,now-self.pointer_kick_at)*18) if self.pointer_kick_at else 0
    pin=self.pointer_base.rotate(kick,resample=Image.Resampling.BICUBIC,center=(24,7)); self.pointer_photo=ImageTk.PhotoImage(pin)
    c.coords(self.pointer_id,w/2-24,h/2+20-d/2-31); c.itemconfig(self.pointer_id,image=self.pointer_photo)
 def spin(self):
    if self.spinning or len(self.items)<2:return
    self.spinning=True; self.spin_items=list(self.items); self.remove_on_spin=self.remove.get(); self.spin_index=secrets.randbelow(len(self.spin_items)); self.text.config(state="disabled"); self.spinbtn.config(state="disabled"); self.result.config(text="Крутим…",fg=MUTED); self.duration=4800
    self.started=time.perf_counter(); self.last_frame=self.started; self.startangle=self.angle; step=360/len(self.spin_items); frac=.12+secrets.randbelow(761)/1000; target=(-((self.spin_index+frac)*step))%360; turns=5+secrets.randbelow(3); self.delta=turns*360+(target-self.startangle)%360; self.prev_sector=None; self.last_tick_at=0; self.frame()
 def frame(self):
    now=time.perf_counter(); t=min(1,(now-self.started)/(self.duration/1000)); ease=1-(1-t)**4; self.angle=(self.startangle+self.delta*ease)%360; sector=int(((-self.angle)%360)//(360/len(self.spin_items)))
    if sector!=self.prev_sector:
      self.pointer_kick_at=now; self.pointer_direction=1
      crossed=self.prev_sector is not None
      if crossed and self.sound.get() and winsound and now-self.last_tick_at>=.028:
        winsound.PlaySound(self.tickfile,winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT); self.last_tick_at=now
    self.prev_sector=sector; self.draw()
    if t<1:
      elapsed=time.perf_counter()-now; self.r.after(max(1,round((self.frame_period-elapsed)*1000)),self.frame)
    else:
      idx=self.spin_index; winner=self.spin_items[idx]; self.result.config(text="✦   "+winner+"   ✦",fg=TXT); self.spinning=False; self.text.config(state="normal")
      from datetime import datetime
      stamp=datetime.now().strftime("%H:%M:%S")
      row=f"{stamp}   ·   {winner}"; self.history.insert(0,row); self.history_box.insert(0,row)
      if self.history_box.size()>20:self.history_box.delete(20)
      if self.remove_on_spin: self.save_action(); self.removed.append(winner); del self.items[idx]; self.text.delete("1.0","end"); self.text.insert("1.0","\n".join(self.items)); self.restore.config(state="normal"); self.sync()
      else:self.spinbtn.config(state="normal" if len(self.items)>1 else "disabled")
      if self.remove_on_spin:
        if len(self.items)==1:
          self.play_victory()
        elif self.sound.get():
          self.play_result()
      else:
        self.play_victory()

if __name__=="__main__":
 root=tk.Tk(); App(root); root.mainloop()
