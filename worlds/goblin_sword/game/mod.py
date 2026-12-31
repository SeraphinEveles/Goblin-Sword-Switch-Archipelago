"""What the mod changes in Goblin Sword, as scripts that take the place of ones the game never runs."""
import hashlib

from .gmdata import END, GameData, Ins, PatchError
from .gml import compile_gml

GAME_SHA256 = "4f87a003110e22d986a4b8f9a13da2825add5709db6320df67fdfec72a22c8d6"
GAME_SIZE = 163722996
PORT = 43390
PROTOCOL = 3

# Scripts that nothing calls. FakeTileAlphaSet and FakeTileAlphaReset look unused too, but the engine runs them:
# the player's code gives their numbers to layer_script_begin and layer_script_end, to fade walls that hide a passage.
DEAD = ["enemy_fire_bullet", "approach", "round_n", "draw_self_flash", "smooth_rotate", "smooth_rotate2", "flip",
        "inventory_create", "inventory_add_item", "inventory_draw", "inventory_use_item", "inventory_enable_item",
        "collision_line_first", "range_finder", "gamepad_button_check_released_any", "gamepad_button_check_all",
        "gamepad_button_check_pressed_all", "ini_save", "ini_load", "addtreasure", "scr_text"]
# The only code that used scr_text. No room holds this object and nothing creates it.
DEAD_EVENTS = ["gml_Object_obj_spawner_Step_0"]

# The game asks the client for news with small web requests, a few times a second. It never listens or waits:
# the runtime's own server freezes in Ryujinx as soon as a client is connected.
#
# The mod keeps its state in globals that only those unused scripts mention:
#   bobin = ds_map of settings (below), inventory = messages not delivered yet,
#   player_stamina = the request under way or -1, item = frames until the next request, or until this one is given up
#
# The ds_map also overrides the save: gs_load and gs_loadfast look a key up there first. That is how the client
# says what the player owns, so nothing has to be written while a menu has the save open. What the game itself
# writes is passed on to the client, which is how checks are noticed.
#   file, sid, seed = this seed's own save (seed only exists once the client has started a session)
#   ack = the last batch of messages taken, coins and credited = coins sent by the multiworld and paid out
#   shop_<menu>_<id> = what a shop check holds
HANDLE = "range_finder"
ASYNC = "collision_line_first"
ROOM_START = "smooth_rotate2"
LEVEL_TAG = 'string(global.world) + "_" + string(global.level)'

INIT_SRC = """
global.bobin = ds_map_create();
ds_map_add(global.bobin, "coin_mult", 1);
ds_map_add(global.bobin, "sent", 0);
ds_map_add(global.bobin, "file", "gs_data");
ds_map_add(global.bobin, "sid", "");
ds_map_add(global.bobin, "ack", 0);
ds_map_add(global.bobin, "coins", 0);
ds_map_add(global.bobin, "credited", 0);
ds_map_add(global.bobin, "kind0", "weapon");
ds_map_add(global.bobin, "kind1", "armor");
ds_map_add(global.bobin, "kind2", "item");
ds_map_add(global.bobin, "net", os_is_network_connected());
global.inventory = "";
global.player_stamina = -1;
global.item = 60;
show_debug_message("AP: start, network " + string(ds_map_find_value(global.bobin, "net")));
"""

# Object 81 is the player and 83 the end of a stage, which keeps the save open.
STEP_SRC = f"""
if (ds_map_find_value(global.bobin, "net")) {{
    global.item = global.item - 1;
    if (global.item < 1) {{
        ds_map_replace(global.bobin, "sent", string_length(global.inventory));
        global.item = 600;
        global.player_stamina = http_post_string("http://127.0.0.1:{PORT}/", "GOBLINSWORD|{PROTOCOL}|"
            + string(global.world) + "|" + string(global.level) + "|" + string(global.gemcount) + "|" + string(room)
            + "|" + string(ds_map_find_value(global.bobin, "ack")) + "|" + ds_map_find_value(global.bobin, "sid")
            + "~" + global.inventory);
        if (ds_map_find_value(global.bobin, "coins") > ds_map_find_value(global.bobin, "credited")) {{
            if (instance_exists(81) && !instance_exists(83)) {{
                global.gemcount = global.gemcount + ds_map_find_value(global.bobin, "coins")
                    - ds_map_find_value(global.bobin, "credited");
                gs_save(gs_load("gem_bank") + ds_map_find_value(global.bobin, "coins")
                    - ds_map_find_value(global.bobin, "credited"), "gem_bank");
                ds_map_replace(global.bobin, "credited", ds_map_find_value(global.bobin, "coins"));
                gs_save(ds_map_find_value(global.bobin, "coins"), "ap_coins");
            }}
        }}
    }}
}}
"""

# Messages are "LETTER|body":
#   A|n             batch n is taken
#   N|line 1|line 2 show a note
#   M|n             coin multiplier
#   B|n             coins sent so far in this seed
#   K|key|number    override a key of the save
#   L|key|text      the same with text
#   C|id            start this seed's session. Only sent on the title screen, where the save is closed.
#   O| Q|key E|     open the save, tell what a key holds if it holds anything, close it
HANDLE_SRC = """
var kind = string_copy(argument0, 1, 1);
var body = string_delete(argument0, 1, 2);
var cut = string_pos("|", body);
if (kind == "K") {
    ds_map_replace(global.bobin, string_copy(body, 1, cut - 1), real(string_delete(body, 1, cut)));
    exit;
}
if (kind == "L") {
    ds_map_replace(global.bobin, string_copy(body, 1, cut - 1), string_delete(body, 1, cut));
    exit;
}
if (kind == "Q") {
    if (ini_read_real("gs_section", body, 0) > 0)
        global.inventory = global.inventory + "W|" + body + "|" + string(ini_read_real("gs_section", body, 0)) + "~";
    exit;
}
show_debug_message("AP: " + argument0);
if (kind == "A") ds_map_replace(global.bobin, "ack", real(body));
if (kind == "N") {
    show_notif(string_delete(body, 1, cut), string_copy(body, 1, cut - 1));
    global.inventory = global.inventory + "OK|N~";
}
if (kind == "M") {
    ds_map_replace(global.bobin, "coin_mult", real(body));
    global.inventory = global.inventory + "OK|M~";
}
if (kind == "B") ds_map_replace(global.bobin, "coins", real(body));
if (kind == "O") ini_open(ds_map_find_value(global.bobin, "file"));
if (kind == "E") ini_close();
if (kind == "C") {
    ds_map_replace(global.bobin, "sid", body);
    ds_map_replace(global.bobin, "file", "ap_" + body);
    ds_map_replace(global.bobin, "seed", 1);
    if (gs_load("langcheck") == 0) {
        gs_save(global.language, "lang");
        gs_save(global.volmusic, "musicvol");
        gs_save(global.volsound, "soundvol");
        gs_save(global.controltype, "controltype");
        gs_save(1, "langcheck");
    }
    global.weapon = gs_load("weapon");
    if (global.weapon == 0) global.weapon = 3;
    global.armor = gs_load("armor");
    if (global.armor == 0) global.armor = 1;
    global.relic = gs_load("item");
    if (global.relic == 0) global.relic = 9;
    global.falconimproved = gs_load("falcon_update");
    global.gemcount = gs_load("gem_bank");
    ds_map_replace(global.bobin, "coins", 0);
    ds_map_replace(global.bobin, "credited", gs_load("ap_coins"));
}
"""

# The answer is "GS~" and then messages that each end in "~". Anything else is not the client.
ASYNC_SRC = f"""
if (ds_map_find_value(async_load, "id") == global.player_stamina) {{
    var status = ds_map_find_value(async_load, "status");
    if (status < 1) {{
        global.player_stamina = -1;
        global.item = 120;
        if (status == 0) {{
            var text = ds_map_find_value(async_load, "result");
            if (string_copy(text, 1, 3) == "GS~") {{
                global.item = 15;
                global.inventory = string_delete(global.inventory, 1, ds_map_find_value(global.bobin, "sent"));
                text = string_delete(text, 1, 3);
                var cut = string_pos("~", text);
                while (cut > 0) {{
                    {HANDLE}(string_copy(text, 1, cut - 1));
                    text = string_delete(text, 1, cut);
                    cut = string_pos("~", text);
                }}
            }}
        }}
    }}
}}
"""

LOAD_SRC = """
if (ds_map_exists(global.bobin, argument0)) return ds_map_find_value(global.bobin, argument0);
"""
SAVE_SRC = """
if (ds_map_exists(global.bobin, "seed")) {
    if (argument0 > 0) global.inventory = global.inventory + "W|" + argument1 + "|" + string(argument0) + "~";
}
"""

# Runs when the title screen opens.
TITLE_SRC = """
if (!ds_map_find_value(global.bobin, "net")) show_notif("TURN ON GUEST INTERNET ACCESS", "ARCHIPELAGO IS OFF");
"""
# Runs when something is chosen on the title screen: 1 is Start.
START_SRC = """
if (self.menu_commited == 1 && !ds_map_exists(global.bobin, "seed")) {
    show_notif("CONNECT THE CLIENT TO A ROOM FIRST", "ARCHIPELAGO");
    self.menu_commited = -1;
    self.menu_control = 1;
}
"""

# Crystals and chests count as soon as they are taken. The game would forget them unless the stage is finished.
CRYSTAL_NEW_SRC = f"""
self.fnama = "c_" + {LEVEL_TAG} + "_" + string(self.x) + "_" + string(self.y);
if (gs_load(self.fnama)) {{
    instance_destroy();
    exit;
}}
"""
CRYSTAL_GOT_SRC = f"""
gs_save(1, self.fnama);
gs_save(global.crystalcount, "cc_" + {LEVEL_TAG});
"""
ROOM_START_SRC = f"""
if (instance_exists(81)) {{
    if (gs_load("crystals_" + {LEVEL_TAG}) == 0) global.crystalcount = gs_load("cc_" + {LEVEL_TAG});
}}
"""
CHEST_SRC = f"""
gs_save(1, "treasure" + string(self.ip + 1) + "_" + {LEVEL_TAG});
"""

# Stage 18 in the list is the bonus stage. The game compares its number with the stages opened so far.
BONUS_SHOWN_SRC = 'return self.levelsUnlocked * (1 - (stage == 18)) + 18 * (stage == 18) ' \
                  '* gs_loadfast("ap_bonus" + string(global.world));'
BONUS_PICK_SRC = """
if (self.menu_cursor == 18) {
    if (gs_loadfast("ap_bonus" + string(global.world))) {
        self.levelsUnlocked = 18;
    } else {
        if (self.levelsUnlocked > 17) self.levelsUnlocked = 17;
    }
}
"""

# A shop check can be bought whether or not its usual goods are owned. The save remembers what was bought, the
# overrides say what is owned.
SHOP_KEY = 'ds_map_find_value(global.bobin, "kind" + string(self.submenu)) + string(self.itemid) + "_unlock"'
SHOP_CHECK = '"shop_" + string(self.submenu) + "_" + string(self.itemid)'
SHOP_UNSOLD = f"""ds_map_exists(global.bobin, {SHOP_CHECK}) && ini_read_real("gs_section", {SHOP_KEY}, 0) == 0"""
# Confirm equips what is owned and buys what is not.
SHOP_PICK_SRC = f"""
if (self.unlocked_) {{
    event_user(4);
}} else {{
    if (ds_map_exists(global.bobin, {SHOP_CHECK})) {{
        if ({SHOP_UNSOLD}) event_user(3);
    }} else {{
        if (!self.hidden_) event_user(3);
    }}
}}
"""
# Minus buys a check, owned or not. Elsewhere it goes on hiding the menu, which Plus always does.
SHOP_BUY_SRC = f"""
if (global.keySelectPressed && self.visible) {{
    self.menu_cursor2 = self.menu_cursor;
    event_user(self.submenu);
    if ({SHOP_UNSOLD}) {{
        global.keySelectPressed = 0;
        event_user(3);
    }}
}}
"""
# The title takes turns, two seconds each: the check's item, who it is for, and for owned gear its name and the price.
SHOP_SHOW_SRC = f"""
if (ds_map_exists(global.bobin, {SHOP_CHECK})) {{
    if ({SHOP_UNSOLD}) {{
        if (self.unlocked_) {{
            if (get_timer() / 1000000 % 8 >= 2) {{
                self.title = "MINUS: BUY " + string(self.aprice);
                if (get_timer() / 1000000 % 8 >= 4) self.title = ds_map_find_value(global.bobin, {SHOP_CHECK});
                if (get_timer() / 1000000 % 8 >= 6)
                    self.title = "FOR " + ds_map_find_value(global.bobin, "for_" + {SHOP_CHECK});
            }}
        }} else {{
            self.title = ds_map_find_value(global.bobin, {SHOP_CHECK});
            if (get_timer() / 1000000 % 4 >= 2)
                self.title = "FOR " + ds_map_find_value(global.bobin, "for_" + {SHOP_CHECK});
            self.st1 = "A CHECK FOR";
            self.st2 = ds_map_find_value(global.bobin, "for_" + {SHOP_CHECK});
            self.st3 = "";
        }}
    }} else {{
        if (!self.unlocked_) {{
            self.title = "SOLD OUT";
            self.aprice = 0;
            self.st1 = "";
            self.st2 = "";
            self.st3 = "";
        }}
    }}
}}
"""
# After buying, the game equips the goods. A check's goods may not be owned.
SHOP_BOUGHT_SRC = f"""
if (!ds_map_exists(global.bobin, {SHOP_CHECK})) event_user(4);
"""


def script(data, name, source):
    code = f"gml_Script_{name}"
    data.replace_code(code, compile_gml(data, source, data.local_vars(code)))


def before(data, name, source):
    """Run a script before a code entry. Where the script ends, the game's own code goes on."""
    old = data.decode(name)
    data.replace_code(name, joined(compile_gml(data, source), old) + old)


def after(data, name, source):
    """Run a script where a code entry ends (not where it exits early)."""
    old, new = data.decode(name), compile_gml(data, source)
    data.replace_code(name, joined(old, new) + new)


def joined(first, second):
    """`first`, made to go on into `second` where it would end."""
    for ins in first:
        if ins.target is END:
            ins.target = second[0]
    return first


def replace(data, name, start, end, source, known=None):
    """Put a script in place of the instructions from one position to another, in the game's own numbering.
    A script that is one `return` leaves its value for the code after it."""
    old, new = data.decode(name), compile_gml(data, source, known=known)
    if source.startswith("return "):
        new.pop()  # only its value is wanted
    i, j = (next(k for k, ins in enumerate(old) if ins.pos == 4 * p) for p in (start, end))
    if any(ins.target in old[i + 1:j] for ins in old[:i] + old[j:] if ins.target):
        raise PatchError(f"{name} jumps into the part to replace.")
    first = (new or old[j:])[0]
    for ins in old[:i] + old[j:]:
        if ins.target is old[i] and i != j:
            ins.target = first
    if i == j:
        for ins in old:
            if ins.target is old[i]:
                ins.target = first
    data.replace_code(name, old[:i] + joined(new, old[j:]) + old[j:])


def expect(data, name, position, op, thing=None):
    """Check that the game's code is what a patch counts on."""
    ins = next((i for i in data.decode(name) if i.pos == 4 * position), None)
    got = ins and ins.ref and (data.var_name if ins.ref[0] == "v" else data.func_name)[ins.ref[1]]
    if ins is None or ins.op != op or thing and got != thing:
        raise PatchError(f"{name} is not as expected.")


def own_save_file(data):
    """Open this seed's save wherever the game opens its one save file."""
    text = data.strings["gs_data"].to_bytes(4, "little")
    count = 0
    for name in list(data.code):
        p, end = data.span(data.code[name])
        if data.code[name] not in data.new_code and text not in data.d[p:end]:
            continue
        code, k = data.decode(name), 0
        while k < len(code):
            if code[k].word >> 16 == 0xC006 and code[k].extra == text:
                new = compile_gml(data, 'return ds_map_find_value(global.bobin, "file");')[:-1]
                nxt = code[k + 1]
                if nxt.word == 0x07560000:
                    del code[k + 1]
                elif nxt.op == 0x45:
                    nxt.word = nxt.word & 0xFF0FFFFF | 0x00500000
                else:
                    raise PatchError(f"{name} uses the save's name in an unknown way.")
                for ins in code:
                    if ins.target is code[k]:
                        ins.target = new[0]
                code[k:k + 1] = new
                count += 1
            k += 1
        data.replace_code(name, code)
    if count != 9:
        raise PatchError(f"The game opens its save in {count} places, not 9.")


def apply(data: GameData):
    data.retire([f"gml_Script_{n}" for n in DEAD] + DEAD_EVENTS)
    own_save_file(data)
    script(data, HANDLE, HANDLE_SRC)
    script(data, ASYNC, ASYNC_SRC)
    script(data, ROOM_START, ROOM_START_SRC)
    data.add_event("o_game", 7, 62, f"gml_Script_{ASYNC}")
    data.add_event("o_game", 7, 4, f"gml_Script_{ROOM_START}")
    create = "gml_Object_o_game_Create_0"
    # The game sets "bobin" to 0 here and never uses it again. That would lose the mod's settings.
    expect(data, create, 493, 0x45, "bobin")
    replace(data, create, 492, 495, "")
    before(data, create, INIT_SRC)
    before(data, "gml_Object_o_game_Step_0", STEP_SRC)
    for name in ("gs_load", "gs_loadfast"):
        before(data, f"gml_Script_{name}", LOAD_SRC)
    for name in ("gs_save", "gs_savefast"):
        before(data, f"gml_Script_{name}", SAVE_SRC)

    after(data, "gml_Object_o_titlemenu_Create_0", TITLE_SRC)
    expect(data, "gml_Object_o_titlemenu_Step_0", 179, 0xC0, "menu_commited")
    replace(data, "gml_Object_o_titlemenu_Step_0", 179, 179, START_SRC)

    player = "a3c27ebb_a8ab_40d4_8d81_4c4736308dd9"
    gem = f"gml_Object_o_gem_Collision_{player}"
    expect(data, gem, 7, 0xC0, "gemvalue")
    expect(data, gem, 9, 0x0C)
    replace(data, gem, 7, 9, 'return self.gemvalue * ds_map_find_value(global.bobin, "coin_mult");')

    before(data, "gml_Object_o_crystal_Create_0", CRYSTAL_NEW_SRC)
    after(data, f"gml_Object_o_crystal_Collision_{player}", CRYSTAL_GOT_SRC)
    after(data, "gml_Object_o_treasure_Other_10", CHEST_SRC)
    # Every chest holds coins and a check: skip the game's own list of contents.
    chest = "gml_Script_treasurecontent"
    expect(data, chest, 36, 0xC2, "world")
    expect(data, chest, 1547, 0xC1, "rtype1")
    code = data.decode(chest)
    data.replace_code(chest, [i for i in code if not 4 * 36 <= i.pos < 4 * 1547])

    stages = "gml_Object_o_levelselect_Draw_64"
    for position in (143, 325):
        expect(data, stages, position, 0xC0, "levelsUnlocked")
    names = {n: k for n, k in data.local_vars(stages).items() if n == "stage"}
    for position in (325, 143):
        replace(data, stages, position, position + 2, BONUS_SHOWN_SRC, names)
    stages = "gml_Object_o_levelselect_Step_0"
    expect(data, stages, 399, 0xC0, "menu_cursor")
    replace(data, stages, 399, 399, BONUS_PICK_SRC)

    shop = "gml_Object_o_shopscroller_"
    expect(data, shop + "Step_0", 171, 0xC2, "keySelectPressed")
    replace(data, shop + "Step_0", 171, 171, SHOP_BUY_SRC)
    expect(data, shop + "Step_0", 590, 0xC0, "unlocked_")
    expect(data, shop + "Step_0", 611, 0xC0, "submenu")
    replace(data, shop + "Step_0", 590, 611, SHOP_PICK_SRC)
    expect(data, shop + "Other_13", 425, 0x84)
    expect(data, shop + "Other_13", 427, 0xD9, "event_user")
    replace(data, shop + "Other_13", 425, 430, SHOP_BOUGHT_SRC)
    for event in ("10", "11", "12"):
        after(data, shop + f"Other_{event}", SHOP_SHOW_SRC)


def patch_file(source, target):
    """Writes the modded data file. `source` is never changed."""
    digest = hashlib.sha256()
    with open(source, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            digest.update(part)
        if digest.hexdigest() != GAME_SHA256:
            raise PatchError("This game.win is not the unmodified one from Goblin Sword 1.2.0.")
        size = f.tell()
        f.seek(0)
        data = GameData(f.read(24 << 20), size)
        apply(data)
        head, skip, block = data.build()
        f.seek(skip)
        with open(target, "wb") as out:
            out.write(head)
            out.write(block)
            for part in iter(lambda: f.read(1 << 20), b""):
                out.write(part)
