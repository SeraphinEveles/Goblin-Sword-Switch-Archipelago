"""Step 2: writes the rest of the PopTracker pack into poptracker/. Needs Pillow and GAME_WIN."""
import sys;from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent;sys.path.insert(0,str(ROOT/'worlds/goblin_sword'))
from art import *
import data,json,os,re
from PIL import ImageDraw,ImageFont,ImageOps
P=str(ROOT/'poptracker');K=3
for d in('images/items','images/checks','items','locations','layouts','maps','scripts'):os.makedirs(f'{P}/{d}',exist_ok=True)
R=json.load(open(HERE/'stages.json'));shop=json.load(open(HERE/'slots.json'))
def J(p,o):json.dump(o,open(f'{P}/{p}','w'),indent=1)
def font(n):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
def code(n):return re.sub(r'[^a-z0-9]+','_',n.lower().replace("'",'')).strip('_')
def icon(f,size=40,fill=36):
    b=f.getbbox();f=f.crop(b);k=min(fill/f.width,fill/f.height)
    f=f.resize((max(1,round(f.width*k)),max(1,round(f.height*k))),Image.LANCZOS if k<1 else Image.NEAREST) if k<1 or k>=2 else f
    o=Image.new('RGBA',(size,size));o.alpha_composite(f,((size-f.width)//2,(size-f.height)//2));return o
def label(im,t,n=13,y=None,col='white'):
    im=im.copy();d=ImageDraw.Draw(im);f=font(n);w=d.textlength(t,font=f)
    d.text(((im.width-w)/2,im.height-n-3 if y is None else y),t,font=f,fill=col,stroke_width=2,stroke_fill='black');return im
slot={(int(k[0]),v):int(k[2:]) for k,v in shop.items()}
SH=[frames('s_inventory_weapon'),frames('s_inventory_armor'),frames('s_inventory_item')]
SO=frames('s_souvenir_inventory');SOF=dict(zip(data.SOUVENIRS,(0,1,2,3,4,5,6,7,16,17)))
items=[];ITEM={}
def item(name,img,typ='toggle',c=None,**k):
    c=c or code(name);img.save(f'{P}/images/items/{c}.png');items.append({'name':name,'type':typ,'img':f'images/items/{c}.png','codes':c,**k});return c
ART={}
for kind,table in enumerate((data.WEAPONS,data.ARMOR,data.RELICS)):
    for n,v in table.items():
        im=ART[n]=icon(SH[kind][slot[kind,v[0]]]);c=item(n,im);ITEM[data.ITEM_IDS[n]]=c
for n,f in SOF.items():ITEM[data.ITEM_IDS[n]]=item(n,icon(SO[f]))
box=frames('s_levelbox_locked')[0];lev=icon(frames('s_levelbox')[0],40,40)
blank=lev.copy();ImageDraw.Draw(blank).rectangle((4,18,35,33),fill=lev.getpixel((20,14)))
def stages(name,c,texts,**k):
    st=[]
    for j,t in enumerate(texts):
        p=f'images/items/{c}{j}.png';label(blank,t,14 if len(t)<3 else 12,12).save(f'{P}/{p}');st.append({'img':p,'codes':c,'inherit_codes':False})
    items.append({'name':name,'type':'progressive','allow_disabled':False,'loop':False,'stages':st,**k})
stages('Worlds open (Progressive World)','worlds',['W1','W2','W3','W4','W5','W6'])
stages('Goal: the last world, or all bosses','goal',['W3','W4','W5','W6','ALL'],initial_stage_idx=4)
item('Life Potion (every 4 make an energy bar)',icon(frames('s_pickup_potion')[0]),'consumable','potion',max_quantity=12,overlay_background='#c0101420',overlay_font_size=12);ITEM[2]='potion'
ch=icon(frames('s_tresure_chest_idle')[0]);cr=icon(frames('s_crystal')[0]);sk=icon(frames('s_bossbox')[0],40,40)
for w in range(1,6):ITEM[10+w]=item(f'World {w} Bonus Stage',label(icon(frames('s_quest_item')[0]) if 0 else blank,f'{w}-16',12,12,'#ffd84a'),c=f'bonus{w}')
item('Option: each crystal is a check',label(cr,'EACH',11),c='opt_each',initial_active_state=True)
item('Option: shop checks',label(ART['Midas Sword'],'SHOP',11),c='opt_shop',initial_active_state=True)
item('Follow the game: switch maps by itself',label(icon(frames('s_pickup_map')[0]),'AUTO',11),c='follow',initial_active_state=True)
J('items/items.json',items)
gray=lambda im:Image.merge('RGBA',(*[ImageOps.grayscale(im.convert('RGB')).point(lambda v:v*.45)]*3,im.getchannel('A')))
CK={}
def check(n,im):
    im.save(f'{P}/images/checks/{n}.png');gray(im).save(f'{P}/images/checks/{n}_done.png');CK[n]={'chest_unopened_img':f'images/checks/{n}.png','chest_opened_img':f'images/checks/{n}_done.png'}
three=Image.new('RGBA',(40,40));g=icon(frames('s_crystal')[0],26,24)
for x,y in((7,0),(0,14),(14,14)):three.alpha_composite(g,(x,y))
check('chest',ch);check('crystal',cr);check('crystals',three);check('boss',sk);check('shop',icon(frames('s_ch4_shop')[0]) if 0 else ART['Midas Sword'])
# ---------- maps
maps=[{'name':k,'location_size':26,'location_border_thickness':3,'img':f'images/maps/{k}.png'} for k in R]
CW,RH=66,92;L0=150
bg=(20,22,36);ov=Image.new('RGB',(L0+CW*20+30,RH*6+96),bg);d=ImageDraw.Draw(ov)
lb=frames('s_levelbox')[0].convert('RGBA');bb=frames('s_bossbox')[0].convert('RGBA');OVXY={}
colors=['#5fbf4a','#c98b4a','#8a7f9a','#6fa0a8','#5877b8','#b07ab8']
def cell(w,c,t,im,key,col='white'):
    x=L0+c*CW;y=(w-1)*RH+32;ov.paste(im,(x,y),im);tw=d.textlength(t,font=font(14));d.text((x+30-tw/2,y-19),t,font=font(14),fill=col);OVXY[key]=(x+30,y+30)
plain=lb.copy();ImageDraw.Draw(plain).rectangle((8,26,51,50),fill=lb.getpixel((30,20)))
crb=plain.copy();crb.alpha_composite(three,(10,10))
for w,n in data.STAGES.items():
    y=(w-1)*RH;d.rectangle((0,y+6,ov.width,y+RH+3),fill=(28,31,50) if w%2 else (24,26,42));d.text((16,y+46),f'World {w}',font=font(24),fill=colors[w-1])
    for s in range(1,n+1):cell(w,s-1,f'{w}-{s}',plain,(w,s),'#ffd84a' if s==16 else 'white')
    cell(w,16,'Crystals',crb,(w,'all'))
    for j,(bw,r) in enumerate([b for b in data.BOSSES if b[0]==w]):cell(w,17+j,'Boss',bb,(w,r),'#ff8a7a')
y=6*RH+18;d.text((16,y+16),'Shop',font=font(24),fill='#ffd84a');ov.paste(plain,(L0,y),plain);OVXY['shop']=(L0+30,y+30)
d.text((L0+76,y+20),'31 things to buy, on the Shop tab',font=font(16),fill='#b8bdd6')
ov.save(f'{P}/images/maps/overview.png');maps.append({'name':'overview','location_size':44,'location_border_thickness':4,'img':'images/maps/overview.png'})
SW,SHH=128,132;cols=11
rows=[[(k,n,v[1]) for n,v in t.items() if v[1]] for k,t in((1,data.WEAPONS),(2,data.ARMOR),(3,data.RELICS))]
sm=Image.new('RGB',(SW*13+20,3*SHH+80),bg);d=ImageDraw.Draw(sm);SXY={};y=6
for ttl,row in zip(('Weapons','Armor','Relics'),rows):
    d.text((14,y),ttl,font=font(16),fill='#ffd84a');y+=22
    for j,(k,n,pr) in enumerate(row):
        x=10+j*SW;d.rounded_rectangle((x+3,y,x+SW-3,y+SHH-6),8,fill=(34,38,60));a=ART[n].resize((60,60),Image.NEAREST);sm.paste(a,(x+6,y+4),a)
        SXY[n]=(x+94,y+34);w1=n.rsplit(' ',1);yy=y+68
        for t in w1:d.text((x+SW/2-d.textlength(t,font=font(14))/2,yy),t,font=font(14),fill='white');yy+=17
        t=f'{pr} coins';d.text((x+SW/2-d.textlength(t,font=font(12))/2,y+SHH-23),t,font=font(12),fill='#ffd84a')
    y+=SHH
sm.save(f'{P}/images/maps/shop.png');maps.append({'name':'shop','location_size':40,'location_border_thickness':4,'img':'images/maps/shop.png'})
J('maps/maps.json',maps)
# ---------- locations
LOC={};locs=[]
def sect(name,sec,m,x,y,kind,lid,path,**k):
    LOC[lid]=f'@{path}/{name}/{sec}';v=k.pop('vis',None);s={'name':sec,'item_count':1}
    if v:s['visibility_rules']=v
    o={'name':name,**CK[kind],'map_locations':[{'map':m,'x':x,'y':y,**({'shape':'diamond','size':32} if kind=='crystal' else {})}],'sections':[s],**k}
    return o,{'name':name.split(' ',1)[-1] if lid<10000 else name,'ref':f'{path}/{name}/{sec}'}
I=data.LOCATION_IDS
for w,n in data.STAGES.items():
    kids=[];pa=f'World {w}'
    for s in range(1,n+1):
        r=R[f'{w}-{s}'];refs=[];m=f'{w}-{s}';W,H_=r['size'];ex={'access_rules':[f'bonus{w}']} if s==16 else {}
        cl=lambda x,y,dy:(min(W-16,max(16,round(x/K))),min(H_-16,max(16,round((y+dy)/K))))
        for c,(x,y) in enumerate(r['chests'],1):
            o,f=sect(f'{m} Chest {c}','Chest',m,*cl(x,y,-10),'chest',I[f'{m} Chest {c}'],pa,**ex);kids.append(o);refs.append(f)
        for c,(x,y) in enumerate(r['crystals'],1):
            o,f=sect(f'{m} Crystal {c}','Crystal',m,*cl(x,y,0),'crystal',I[f'{m} Crystal {c}'],pa,vis=['opt_each'],**ex);kids.append(o);refs.append(f)
        o,f=sect(f'{m} All Crystals','All 3 Crystals',m,18,18,'crystals',I[f'{m} All Crystals'],pa,vis=['$per_stage'],**ex);kids.append(o);refs.append(f)
        x,y=OVXY[w,s];kids.append({'name':f'Stage {m}','map_locations':[{'map':'overview','x':x,'y':y}],'sections':refs,**CK['chest'],**ex})
    x,y=OVXY[w,'all'];o,_=sect(f'World {w} Crystals','Crystals Complete','overview',x,y,'crystals',I[data.all_crystals(w)],pa);kids.append(o)
    for (bw,room),b in data.BOSSES.items():
        if bw==w:
            x,y=OVXY[w,room];o,_=sect(b,'Boss','overview',x,y,'boss',I[f'World {w} Boss: {b}'],pa);kids.append(o)
    locs.append({'name':pa,'access_rules':[f'^$can_enter|{w}'],'visibility_rules':[f'$in_seed|{w}'],'children':kids})
kids=[];refs=[]
for _,n,num,pr in data.shop_goods():
    check('buy_'+code(n),ART[n]);o,f=sect(n,f'Buy for {pr} coins','shop',*SXY[n],'buy_'+code(n),I[f'Shop: {n}'],'Shop');kids.append(o);refs.append(f)
x,y=OVXY['shop'];kids.append({'name':'Everything in the shop','map_locations':[{'map':'overview','x':x,'y':y}],'sections':refs,**CK['shop']})
locs.append({'name':'Shop','visibility_rules':['opt_shop'],'children':kids})
J('locations/locations.json',locs)
assert set(LOC)==set(I.values())
# ---------- layout
def grid(h,rows,**k):return {'type':'group','header':h,'content':{'type':'itemgrid','item_size':'36,36','item_margin':'2,2','h_alignment':'center','rows':rows},**k}
def split(l,n):return [l[k:k+n] for k in range(0,len(l),n)]
atk=lambda a:[code(n) for n,v in data.WEAPONS.items() if v[2]==a]
rel=[code(n) for n in data.RELICS];need=['morph_talisman','power_bracer'];rel=need+[r for r in rel if r not in need]
panel={'type':'array','orientation':'horizontal','content':[
 grid('Progress',[['worlds','potion','goal'],['bonus1','bonus2','bonus3','bonus4','bonus5'],['opt_each','opt_shop','follow']]),
 grid('Weapons (rows: attack 1, 2, 3)',[atk(1),atk(2),atk(3)]),
 grid('Relics (first two: World 6)',split(rel,10)),
 grid('Armor',split([code(n) for n in data.ARMOR],5)),
 grid('Souvenirs',split([code(n) for n in data.SOUVENIRS],4))]}
mp=lambda m:{'type':'map','maps':[m]}
tabs=[{'title':'Overview','content':mp('overview')}]+[{'title':f'World {w}','content':{'type':'tabbed','tabs':[{'title':f'{w}-{s}','content':mp(f'{w}-{s}')} for s in range(1,n+1)]}} for w,n in data.STAGES.items()]+[{'title':'Shop','content':mp('shop')}]
J('layouts/tracker.json',{'tracker_default':{'type':'container','background':'#0e101a','content':{'type':'dock','dropshadow':False,'content':[{**panel,'dock':'bottom'},{'type':'tabbed','tabs':tabs}]}}})
J('settings.json',{'smooth_scaling':True,'smooth_map_scaling':True})
J('manifest.json',{'name':'Goblin Sword Archipelago','game_name':'Goblin Sword','package_uid':'goblin_sword_ap','package_version':'1.0.0','platform':'switch','author':'SeraphinEveles','min_poptracker_version':'0.26.2','target_poptracker_version':'0.36.0','versions_url':'https://raw.githubusercontent.com/SeraphinEveles/Goblin-Sword-Switch-Archipelago/main/tracker/versions.json','variants':{'standard':{'display_name':'Map Tracker','flags':['ap']}}})
# ---------- scripts
lua=['ITEM_CODES = {']+[f'  [{k}] = "{v}",' for k,v in sorted(ITEM.items())]+['}','LOCATION_CODES = {']+[f'  [{k}] = "{v}",' for k,v in sorted(LOC.items())]+['}','-- the game\'s own room numbers','ROOM_TABS = {']
for k,n in enumerate(ROOM):
    m=re.fullmatch(r'r_(\d)_(\d+)',n)
    if m and int(m[2])<90:lua.append(f'  [{k}] = {{ "World {m[1]}", "{m[1]}-{m[2]}" }},')
    elif m or n=='r_mapselect':lua.append(f'  [{k}] = {{ "Overview" }},')
    elif n=='r_shop':lua.append(f'  [{k}] = {{ "Shop" }},')
open(f'{P}/scripts/ids.lua','w').write('\n'.join(lua+['}',''])) 
weap='\n'.join(f'  [{a}] = {{ '+', '.join(f'"{c}"' for b in range(a,4) for c in atk(b))+' },' for a in(2,3))
open(f'{P}/scripts/logic.lua','w').write('''local STRONG = {
'''+weap+'''
}
local POTIONS = { [4] = 2, [5] = 4, [6] = 6 }

local function has(code) return Tracker:ProviderCountForCode(code) > 0 end

function per_stage() return not has("opt_each") end

-- The worlds after the goal's world are not in the seed.
function in_seed(world)
  return tonumber(world) <= math.min(Tracker:FindObjectForCode("goal").CurrentStage + 3, 6)
end

local function strong_weapon(attack)
  if not has("opt_shop") then return true end -- the shop always sells one then
  for _, code in ipairs(STRONG[attack]) do
    if has(code) then return true end
  end
  return false
end

-- The same rules as the apworld's. A world that is open but tougher than you are ready for shows as out of logic.
function can_enter(world)
  world = tonumber(world)
  if Tracker:FindObjectForCode("worlds").CurrentStage < world - 1 then return AccessibilityLevel.None end
  local ready = Tracker:ProviderCountForCode("potion") >= (POTIONS[world] or 0)
  if world >= 3 then ready = ready and strong_weapon(world >= 5 and 3 or 2) end
  if world == 6 then ready = ready and has("morph_talisman") and has("power_bracer") end
  return ready and AccessibilityLevel.Normal or AccessibilityLevel.SequenceBreak
end
'''.replace('["$','["$'))
open(f'{P}/scripts/init.lua','w').write('''ScriptHost:LoadScript("scripts/logic.lua")
Tracker:AddItems("items/items.json")
Tracker:AddMaps("maps/maps.json")
Tracker:AddLocations("locations/locations.json")
Tracker:AddLayouts("layouts/tracker.json")
if Archipelago then
  ScriptHost:LoadScript("scripts/ids.lua")
  ScriptHost:LoadScript("scripts/archipelago.lua")
end
''')
open(f'{P}/scripts/archipelago.lua','w').write('''local last_index = -1
local known = {}       -- checks that were already made when we connected
local live = false     -- the client tells which room the game is in
local shown = nil

local function key(name)
  return string.format(name, Archipelago.TeamNumber or 0, Archipelago.PlayerNumber)
end

local function set_section(code, available)
  local section = Tracker:FindObjectForCode(code)
  if section then
    section.AvailableChestCount = available and section.ChestCount or 0
    if Highlight and section.Highlight ~= nil then section.Highlight = Highlight.None end
  end
end

-- Switches only when the place changes, so you can look at another map until you move on.
local function show_tabs(tabs)
  if not tabs or tabs[#tabs] == shown then return end
  shown = tabs[#tabs]
  if Tracker:FindObjectForCode("follow").Active then
    for _, tab in ipairs(tabs) do Tracker:UiHint("ActivateTab", tab) end
  end
end

local function on_clear(slot_data)
  last_index, known, live, shown = -1, {}, false, nil
  for _, code in pairs(ITEM_CODES) do
    local item = Tracker:FindObjectForCode(code)
    if item.Type == "consumable" then item.AcquiredCount = 0 else item.Active = false end
  end
  Tracker:FindObjectForCode("worlds").CurrentStage = 0
  for _, code in pairs(LOCATION_CODES) do set_section(code, true) end
  for _, id in ipairs(Archipelago.CheckedLocations or {}) do known[id] = true end

  slot_data = slot_data or {}
  Tracker:FindObjectForCode("goal").CurrentStage = (slot_data["goal"] or 7) - 3
  Tracker:FindObjectForCode("opt_each").Active = (slot_data["crystal_checks"] or 1) == 1
  local shop = slot_data["shop_checks"]
  Tracker:FindObjectForCode("opt_shop").Active = shop == nil or shop == true or shop == 1

  if Archipelago.PlayerNumber and Archipelago.PlayerNumber > -1 then
    local keys = { key("goblin_sword_room_%d_%d"), key("_read_hints_%d_%d") }
    Archipelago:SetNotify(keys)
    Archipelago:Get(keys)
  end
end

local function on_item(index, item_id)
  if index <= last_index then return end
  last_index = index
  if item_id == 1 then
    local worlds = Tracker:FindObjectForCode("worlds")
    worlds.CurrentStage = math.min(worlds.CurrentStage + 1, 5)
    return
  end
  local item = ITEM_CODES[item_id] and Tracker:FindObjectForCode(ITEM_CODES[item_id])
  if not item then return end
  if item.Type == "consumable" then item.AcquiredCount = item.AcquiredCount + 1 else item.Active = true end
end

local function on_location(id)
  if LOCATION_CODES[id] then set_section(LOCATION_CODES[id], false) end
  if live or known[id] then return end
  -- Without a client that tells the room, a new check still shows where the game is.
  local world, stage = id // 1000, id % 1000 // 10
  if id >= 10000 then show_tabs({ "Shop" })
  elseif stage <= 16 then show_tabs({ "World " .. world, world .. "-" .. stage })
  elseif id % 1000 ~= 999 then show_tabs({ "Overview" }) end
end

local function show_hints(hints)
  if not Highlight or type(hints) ~= "table" then return end
  local looks = { [0] = Highlight.Unspecified, [10] = Highlight.NoPriority, [20] = Highlight.Avoid,
                  [30] = Highlight.Priority, [40] = Highlight.None }
  for _, hint in ipairs(hints) do
    if hint.finding_player == Archipelago.PlayerNumber and LOCATION_CODES[hint.location] then
      local section = Tracker:FindObjectForCode(LOCATION_CODES[hint.location])
      if section then section.Highlight = hint.found and Highlight.None or looks[hint.status] or Highlight.Unspecified end
    end
  end
end

local function on_storage(name, value)
  if name == key("goblin_sword_room_%d_%d") then
    if type(value) == "number" then
      live = value >= 0
      show_tabs(ROOM_TABS[math.floor(value)])
    end
  elseif name == key("_read_hints_%d_%d") then
    show_hints(value)
  end
end

Archipelago:AddClearHandler("goblin sword clear", on_clear)
Archipelago:AddItemHandler("goblin sword item", on_item)
Archipelago:AddLocationHandler("goblin sword location", on_location)
Archipelago:AddRetrievedHandler("goblin sword retrieved", on_storage)
Archipelago:AddSetReplyHandler("goblin sword set reply", on_storage)
''')
open(f'{P}/CREDITS.txt','w').write('Goblin Sword is by Gelato Games. The icons and stage maps are drawn from the game\'s own data.\nPack scripts: MIT license.\n')
