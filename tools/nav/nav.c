/* nav.c: console-style button navigation for Grimvalor's menus on a pad (the Android build only has a cursor
 * moved by the stick). Placed in libil2cpp.so over the unused NativeGamesSignIn code and called from
 * GamePad.UpdateGamepad instead of GamePad.ProcessCursorTouches (which it calls at the end), so it runs only
 * while the game's pad cursor is active (menus).
 *
 * While the stick or the d-pad is pushed, the cursor is held on a button: on the first push it goes to the
 * nearest one; on each step of the game's own axis repeat (navStateChanged) it goes to the next button in that
 * direction. Buttons are the active NGUI UIButtons (enabled), UIEventTriggers, UIEventListeners and the game's
 * MenuTabButtons and MapActButtons, at the centre of their
 * widgets (NGUIMath.CalculateAbsoluteWidgetBounds). The game's cursor code then
 * hovers (highlight) and clicks the button under the cursor as before.
 * Everything is called by address (see build.sh); no globals (the code page is read-only). */

typedef struct { float x, y, z; } vec3;
typedef unsigned long size_t;

void *il2cpp_domain_get(void);
void **il2cpp_domain_get_assemblies(void *domain, size_t *size);
void *il2cpp_assembly_get_image(void *assembly);
void *il2cpp_class_from_name(void *image, const char *ns, const char *name);
void *il2cpp_class_get_type(void *klass);
void *il2cpp_type_get_object(void *type);

void *Object_FindObjectsOfType(void *type, void *mi);
void *Component_get_transform(void *c, void *mi);
void *Component_get_gameObject(void *c, void *mi);
int GameObject_get_activeInHierarchy(void *go, void *mi);
vec3 Transform_get_position(void *t, void *mi);
void Transform_set_position(void *t, vec3 v, void *mi);
int UIButton_get_isEnabled(void *b, void *mi);
void GamePad_ProcessCursorTouches(void *gp, void *mi);
void GameObject_SetActive(void *go, int value, void *mi);
void MainMenuController_InitChooseSaveScreen(void *mmc, void *mi);
typedef struct { vec3 center, extents; } bounds;
bounds NGUIMath_CalculateAbsoluteWidgetBounds(void *trans, void *mi);   /* returned through x8 */
void *il2cpp_string_new(const char *s);
void Debug_Log(void *message, void *mi);
void ButtonHoverEffect_OnHoverChanged(void *e, int hovered, void *mi);
void UIButton_SetState(void *b, int state, int immediate, void *mi);
vec3 Transform_get_localScale(void *t, void *mi);
void Transform_set_localScale(void *t, vec3 v, void *mi);
int Input_GetKeyDown(int key, void *mi);
int Input_GetKey(int key, void *mi);
int Input_GetKeyUp(int key, void *mi);
int Time_get_frameCount(void *mi);
void *Component_GetComponentsInChildren(void *c, void *type, void *mi);
typedef struct { float r, g, b, a; } color;
color UIWidget_get_color(void *w, void *mi);
void UIWidget_set_color(void *w, color c, void *mi);
void *Component_GetComponent(void *c, void *type, void *mi);
bounds Collider_get_bounds(void *col, void *mi);   /* returned through x8 */
int Collider_get_enabled(void *col, void *mi);
vec3 Camera_WorldToScreenPoint(void *cam, vec3 p, void *mi);
int UICamera_Raycast(vec3 screen, void *mi);
void *UICamera_get_hoveredObject(void *mi);
void *GameObject_GetComponent(void *go, void *type, void *mi);
void MenuTabButton_OnPress(void *tab, int pressed, void *mi);
void *Transform_get_root(void *t, void *mi);
int PlayerPrefs_GetInt(void *key, int def, void *mi);
void PlayerPrefs_SetInt(void *key, int value, void *mi);
void PlayerPrefs_Save(void *mi);
void *FPSCounter_CreateFPSCounter(void *parent, void *font, void *mi);
void GraphicsSettingsDialog_Init(void *dlg, void *mi);
float UIProgressBar_get_value(void *pb, void *mi);
void UIProgressBar_set_value(void *pb, float v, void *mi);
void UILabel_set_text(void *l, void *s, void *mi);
void *UILabel_get_text(void *l, void *mi);
void *Transform_get_parent(void *t, void *mi);
void *GameObject_get_transform(void *go, void *mi);
void Application_set_targetFrameRate(int fps, void *mi);
void GraphicsSettingsDialog_UpdateCheckmarks(void *dlg, void *mi);
void gfx_init_hook(void *dlg, void *mi);
void MenuTabButton_SetState(void *tab, int state, void *mi);
void UILabel_set_effectStyle(void *l, int style, void *mi);
void UILabel_set_overflowMethod(void *l, int m, void *mi);
void UILabel_set_fontSize(void *l, int size, void *mi);
int UILabel_get_fontSize(void *l, void *mi);
void UILabel_set_effectColor(void *l, color c, void *mi);
int Transform_IsChildOf(void *t, void *parent, void *mi);
void *EffectTemplates_get_Instance(void *mi);
void *SoundEffect_PlayOneShot(void *se, int hasSceneSounds, void *mi);
void *Object_get_name(void *o, void *mi);
void Behaviour_set_enabled(void *b, int on, void *mi);
void *Component_GetComponentsInChildrenAll(void *c, void *type, int inactive, void *mi);
void *GamePad_get_Instance(void *mi);
int GamePad_get_isCursorActive(void *gp, void *mi);

#if defined(NAV_DEBUG) || defined(SL_DEBUG) || defined(SND_DEBUG) || defined(TAB_DEBUG)
/* a line in the Unity log: "nav <label> v1 v2 ..." (floats x1000) */
__attribute__((noinline)) static void dbg(const char *label, const int *v, int n) {
    char buf[192];
    int p = 0;
    const char *t = "nav ";
    while (*t) buf[p++] = *t++;
    while (*label && p < 60) buf[p++] = *label++;
    for (int i = 0; i < n && p < 170; i++) {
        int x = v[i];
        char tmp[12];
        int k = 0, neg = x < 0;
        unsigned u = neg ? -(unsigned)x : (unsigned)x;
        do { tmp[k++] = '0' + u % 10; u /= 10; } while (u);
        buf[p++] = ' ';
        if (neg) buf[p++] = '-';
        while (k) buf[p++] = tmp[--k];
    }
    buf[p] = 0;
    Debug_Log(il2cpp_string_new(buf), 0);
}
#endif

/* GamePad fields: the move axes (left stick, and the d-pad in the game's own map) and the d-pad axes */
#define GP_MOVE_H 0x20
#define GP_MOVE_V 0x28
#define GP_DPAD_H 0x40
#define GP_DPAD_V 0x48
#define GP_CURSOR 0x150
/* GamepadAxis fields */
#define AX_VALUE 0x18
#define AX_NAVSTEP 0x1d

#define MAXB 160
#define SEC2 __attribute__((section(".nav2")))   /* the second code area (build.sh) */
#define JB1 331   /* KeyCode.JoystickButton1 (Xbox B: the RG353V's right-hand A) */
#define JB4 334
#define JB5 335   /* L1, R1 */
#define SEL 1.12f   /* the selected button's scale */
#define ZMARK 1.0625f   /* z scale of a selected one */
#define TR 1.30f
#define TG 1.15f
#define TB 0.70f   /* the gold tint */
#define ZTINT 1.125f   /* z scale of a tinted widget */

static inline void *field(void *o, unsigned off) { return *(void **)((char *)o + off); }
static void *ray_hit(void);

static void *find_class_ns(const char *ns, const char *name) {
    size_t n = 0;
    void **as = il2cpp_domain_get_assemblies(il2cpp_domain_get(), &n);
    for (size_t i = 0; i < n; i++) {
        void *k = il2cpp_class_from_name(il2cpp_assembly_get_image(as[i]), ns, name);
        if (k) return k;
    }
    return 0;
}
#define find_class(name) find_class_ns("", name)

/* every component of a class: under the UI root the cursor lives in (cheap), else in the whole scene (a full
 * Object.FindObjectsOfType walks every object of a loaded level: about 20 ms each on this console) */
static void *find_all(void *root, void *klass) {
    if (!klass) return 0;
    void *type = il2cpp_type_get_object(il2cpp_class_get_type(klass));
    return root ? Component_GetComponentsInChildren(root, type, 0) : Object_FindObjectsOfType(type, 0);
}

static void *type_of(const char *ns, const char *name) {
    void *k = find_class_ns(ns, name);
    return k ? il2cpp_type_get_object(il2cpp_class_get_type(k)) : 0;
}

static float axis_value(void *ax) { return ax ? *(float *)((char *)ax + AX_VALUE) : 0.0f; }
static int axis_stepped(void *ax) { return ax && *((unsigned char *)ax + AX_NAVSTEP); }

static float fabsf_(float v) { return v < 0 ? -v : v; }

/* gathers the centres (and half-sizes) of the active buttons of one class; returns the new count */
__attribute__((noinline)) static int gather(void *root, const char *cls, int is_button, vec3 *pos, vec3 *ext, int n,
                                            void *coltype, void *cam) {
    void *k = find_class(cls);
    void *arr = find_all(root, k);
    if (!arr) return n;
    long cnt = *(long *)((char *)arr + 0x18);
    void **items = (void **)((char *)arr + 0x20);
    for (long i = 0; i < cnt && n < MAXB; i++) {
        void *b = items[i];
        if (!b) continue;
        void *go = Component_get_gameObject(b, 0);
        if (!go || !GameObject_get_activeInHierarchy(go, 0)) continue;
        if (is_button && !UIButton_get_isEnabled(b, 0)) continue;
        /* the clickable area: the collider's box (cheap, and exactly where a tap lands); a disabled collider is
         * not clickable; without one, the box of what is drawn */
        void *col = coltype ? Component_GetComponent(b, coltype, 0) : 0;
        bounds bb;
        if (col) {
            if (!Collider_get_enabled(col, 0)) continue;
            bb = Collider_get_bounds(col, 0);
        } else {
            bb = NGUIMath_CalculateAbsoluteWidgetBounds(Component_get_transform(b, 0), 0);
        }
        if (bb.extents.x > 0.0f || bb.extents.y > 0.0f) { pos[n] = bb.center; ext[n] = bb.extents; }
        else { pos[n] = Transform_get_position(Component_get_transform(b, 0), 0); ext[n].x = ext[n].y = ext[n].z = 0.0f; }
        /* only what a tap there would reach: an open dialog's backdrop covers the screen behind it */
        if (cam) {
            vec3 sp = Camera_WorldToScreenPoint(cam, pos[n], 0);
            void *hit = UICamera_Raycast(sp, 0) ? ray_hit() : 0;
            void *ht = hit ? GameObject_get_transform(hit, 0) : 0, *bt = Component_get_transform(b, 0);
            int reach = ht && (Transform_IsChildOf(ht, bt, 0) || Transform_IsChildOf(bt, ht, 0));
#ifdef SL_DEBUG
            if (cls[2] == 'S') {
                int dv[3] = {reach, (int)(pos[n].x * 1000), (int)(pos[n].y * 1000)};
                dbg("slider", dv, 3);
                Debug_Log(hit ? Object_get_name(hit, 0) : il2cpp_string_new("(no hit)"), 0);
            }
#endif
            if (!reach) continue;
        }
        n++;
    }
    return n;
}

static int inbox(void *t, vec3 c, vec3 e) {
    vec3 p = Transform_get_position(t, 0);
    return fabsf_(p.x - c.x) <= e.x && fabsf_(p.y - c.y) <= e.y;
}

/* the gold tint for items that are not plain buttons (their visible parts are often siblings of the clickable
 * object): every widget whose position is inside the selected item's box is tinted (colour multiplied, its z scale
 * set to ZTINT as a mark); marked ones outside it get their colour back. on = 0 takes every tint off. */
__attribute__((noinline)) static void tint_area(void *root, int on, vec3 c, vec3 e) {
    void *k = find_class("UIWidget");
    void *arr = find_all(root, k);
    if (!arr) return;
    long cnt = *(long *)((char *)arr + 0x18);
    void **items = (void **)((char *)arr + 0x20);
    for (long i = 0; i < cnt; i++) {
        void *w = items[i];
        if (!w) continue;
        void *t = Component_get_transform(w, 0);
        vec3 sc = Transform_get_localScale(t, 0);
        int in = on && (sc.z == 1.0f || sc.z == ZTINT) && inbox(t, c, e);
        if (in && sc.z == 1.0f) {
            color col = UIWidget_get_color(w, 0);
            col.r *= TR; col.g *= TG; col.b *= TB;
            UIWidget_set_color(w, col, 0);
            sc.z = ZTINT; Transform_set_localScale(t, sc, 0);
        } else if (!in && sc.z == ZTINT) {
            color col = UIWidget_get_color(w, 0);
            col.r /= TR; col.g /= TG; col.b /= TB;
            UIWidget_set_color(w, col, 0);
            sc.z = 1.0f; Transform_set_localScale(t, sc, 0);
        }
    }
}

/* lights the selected button the way a mouse hover does and puts out the others: UIButtons through
 * UIButton.SetState (Hover 1 / Normal 0; the state is at +0x88), the game's ButtonHoverEffects through
 * OnHoverChanged (its _isHovered at +0x60). Only buttons whose state changes are called. */
__attribute__((noinline)) static void light(void *root, const char *cls, int kind, vec3 tp, float near2) {
    void *k = find_class(cls);
    void *arr = find_all(root, k);
    if (!arr) return;
    long cnt = *(long *)((char *)arr + 0x18);
    void **items = (void **)((char *)arr + 0x20);
    long ni = -1;
    float nd = 1e30f;
    for (long i = 0; i < cnt; i++) {
        void *e = items[i];
        if (!e) continue;
        void *go = Component_get_gameObject(e, 0);
        if (!go || !GameObject_get_activeInHierarchy(go, 0)) continue;
        bounds bb = NGUIMath_CalculateAbsoluteWidgetBounds(Component_get_transform(e, 0), 0);
        float ex = bb.center.x - tp.x, ey = bb.center.y - tp.y, d = ex * ex + ey * ey;
        if (d < nd) { nd = d; ni = i; }
    }
    for (long i = 0; i < cnt; i++) {
        void *e = items[i];
        if (!e) continue;
        int want = i == ni && nd < near2;
        if (kind) {
            /* the selected one a little bigger, whatever its own scale; an enlarged one is marked by its z scale
             * (ZMARK instead of 1; flat UI does not use it), so only those are put back */
            void *t = Component_get_transform(e, 0);
            vec3 sc = Transform_get_localScale(t, 0);
            if (want && sc.z == 1.0f) {
                if (kind == 1) { sc.x *= SEL; sc.y *= SEL; }   /* plain buttons: bigger */
                sc.z = ZMARK; Transform_set_localScale(t, sc, 0);
            } else if (!want && sc.z == ZMARK) {
                if (kind == 1) { sc.x /= SEL; sc.y /= SEL; }
                sc.z = 1.0f; Transform_set_localScale(t, sc, 0);
            }
            if (kind == 2) continue;                          /* not a UIButton: no button state */
            int st = *(int *)((char *)e + 0x88);
            if (st == 3 || st == 2) continue;                 /* disabled or pressed: leave it */
            if (st != want) UIButton_SetState(e, want, 0, 0);
        } else if (*((unsigned char *)e + 0x60) != want) {
            ButtonHoverEffect_OnHoverChanged(e, want, 0);
        }
    }
}


/* L1 / R1 (the game's prev/next buttons, which the Android build reads nowhere): the menu tab to the left or right
 * of the current one (its title is the shown one), pressed as a tap would (MenuTabButton.OnPress) */
__attribute__((noinline)) static void tabs(void *root, int dir) {
    void *k = find_class("MenuTabButton");
    void *arr = find_all(root, k);
    if (!arr) return;
    long cnt = *(long *)((char *)arr + 0x18);
    void **items = (void **)((char *)arr + 0x20);
    void *cur = 0;
    float cx = 0.0f;
    for (long i = 0; i < cnt; i++) {
        void *b = items[i];
        if (!b) continue;
        void *go = Component_get_gameObject(b, 0);
        if (!go || !GameObject_get_activeInHierarchy(go, 0)) continue;
        void *title = field(b, 0x30);
        void *tg = title ? Component_get_gameObject(title, 0) : 0;
        if (tg && GameObject_get_activeInHierarchy(tg, 0)) { cur = b; cx = Transform_get_position(Component_get_transform(b, 0), 0).x; }
    }
    if (!cur) return;
    /* the nearest tab on that side, else the farthest on the other (wrap around) */
    void *best = 0, *wrap = 0;
    float bd = 1e30f, wd = 0.0f;
    for (long i = 0; i < cnt; i++) {
        void *b = items[i];
        if (!b || b == cur) continue;
        void *go = Component_get_gameObject(b, 0);
        if (!go || !GameObject_get_activeInHierarchy(go, 0)) continue;
        float d = (Transform_get_position(Component_get_transform(b, 0), 0).x - cx) * dir;
        if (d > 0.0f && d < bd) { bd = d; best = b; }
        if (d < 0.0f && -d > wd) { wd = -d; wrap = b; }
    }
    if (!best) best = wrap;
    if (best) MenuTabButton_OnPress(best, 1, 0);
}

static int pressed_now(void *gp, unsigned off) {
    unsigned char *b = field(gp, off);
    return b && b[0x18] && b[0x19];                       /* GamepadButton.isDown and stateChanged */
}

/* whether a game object is one of the navigation targets (not, say, a list's drag area) */
static int has_comp(void *go, const char *cls) {
    void *t = type_of("", cls);
    return t && GameObject_GetComponent(go, t, 0);
}

/* (no table of names: this code is copied in without relocations, so a stored pointer would be a link-time
 * address; only PC-relative references work) */
__attribute__((noinline)) static int is_target(void *go) {
    return go && (has_comp(go, "UIButton") || has_comp(go, "UIEventTrigger") || has_comp(go, "UIEventListener") ||
                  has_comp(go, "MenuTabButton") || has_comp(go, "MapActButton") || has_comp(go, "UISlider"));
}

/* the menu "move" sound: the game's own button tap. EffectTemplates.Instance.ui (+0x68) -> UI.buttonTap (+0x18), an
 * Effect prefab -> its sounds (+0x88, a SoundEffect[]): the first one played once, as the shop plays its sounds
 * (SoundEffect.PlayOneShot(false)). The game made no sound for a pad move (it was made for touch). */
SEC2 __attribute__((noinline)) static void move_sound(void *root) {
    (void)root;
    char *et = EffectTemplates_get_Instance(0);
    char *ui = et ? *(char **)(et + 0x68) : 0;
    char *fx = ui ? *(char **)(ui + 0x18) : 0;
    char *arr = fx ? *(char **)(fx + 0x88) : 0;
    void *se = arr && *(long *)(arr + 0x18) > 0 ? *(void **)(arr + 0x20) : 0;
    void *r = se ? SoundEffect_PlayOneShot(se, 0, 0) : 0;
#ifdef SND_DEBUG
    { int dv[5] = {et != 0, ui != 0, fx != 0, se != 0, r != 0}; dbg("tap", dv, 5); }
    if (r) Debug_Log(il2cpp_string_new(*(char **)(*(char **)r + 0x10)), 0);
#else
    (void)r;
#endif
}

/* AudioManager.GlobalMusicVolumeChanged loads the music slider (settings +0x24) through this: the music half as
 * loud (-6 dB) against the sound effects, which were drowned by it on the RG353V's speaker */
__attribute__((naked, section(".nav2"))) void music_level(void) {
    __asm__ volatile("ldr s0, [x8, #0x24]\n\tfmov s1, #0.5\n\tfmul s0, s0, s1\n\tret");
}

/* what the last UICamera.Raycast hit (its static mRayHitObject, +0x1d8; hoveredObject is only the touch's) */
__attribute__((noinline)) static void *ray_hit(void) {
    void *k = find_class("UICamera");
    char *st = k ? *(char **)((char *)k + 0xb8) : 0;     /* Il2CppClass.static_fields */
    return st ? *(void **)(st + 0x1d8) : 0;
}

/* the slider (NGUI UISlider) under the cursor, if any: the raycast hits it or a part of it (its thumb) */
SEC2 __attribute__((noinline)) static void *slider_at(void *cursor, void *ic0) {
    void *cam = field(cursor, 0x28);                     /* GamePadCursor.camera */
    if (!cam) return 0;
    vec3 sp = Camera_WorldToScreenPoint(cam, Transform_get_position(Component_get_transform(ic0, 0), 0), 0);
    if (!UICamera_Raycast(sp, 0)) {
#ifdef SL_DEBUG
        Debug_Log(il2cpp_string_new("sl: raycast hit nothing"), 0);
#endif
        return 0;
    }
    void *go = ray_hit();
#ifdef SL_DEBUG
    Debug_Log(go ? Object_get_name(go, 0) : il2cpp_string_new("sl: no hovered object"), 0);
#endif
    void *st = type_of("", "UISlider");
    if (!go || !st) return 0;
    void *sl = GameObject_GetComponent(go, st, 0);
    if (!sl) {
        void *pt = Transform_get_parent(GameObject_get_transform(go, 0), 0);
        void *pg = pt ? Component_get_gameObject(pt, 0) : 0;
        sl = pg ? GameObject_GetComponent(pg, st, 0) : 0;
    }
#ifdef SL_DEBUG
    Debug_Log(il2cpp_string_new(sl ? "sl: slider" : "sl: not a slider"), 0);
#endif
    return sl;
}

__attribute__((section(".text.entry"))) void nav_hook(void *gp, void *mi) {
    void *mh = field(gp, GP_MOVE_H), *mv = field(gp, GP_MOVE_V);
    void *dh = field(gp, GP_DPAD_H), *dv = field(gp, GP_DPAD_V);
    float h = axis_value(mh), v = axis_value(mv);
    if (fabsf_(axis_value(dh)) > fabsf_(h)) h = axis_value(dh);
    if (fabsf_(axis_value(dv)) > fabsf_(v)) v = axis_value(dv);
    void *cursor = field(gp, GP_CURSOR);
    /* the cursor's ring is never shown, on every screen and from its first frame (the selected button is
     * enlarged instead); it still marks where the game touches */
    void *ic0 = cursor ? field(cursor, 0x20) : 0;
    void *root = ic0 ? Transform_get_root(Component_get_transform(ic0, 0), 0) : 0;
    if (ic0) {
        void *t0 = Component_get_transform(ic0, 0);
        vec3 sc0 = Transform_get_localScale(t0, 0);
        if (sc0.x != 0.0f || sc0.y != 0.0f) { sc0.x = sc0.y = 0.0f; Transform_set_localScale(t0, sc0, 0); }
    }
    int pushed = fabsf_(h) > 0.3f || fabsf_(v) > 0.3f;
    if (cursor) {
        /* the game's menu click (menuBackButton +0x58 after the swap, see back_hook) is also bound to L1 and R1:
         * in menus it follows only the right-hand A (Unity JoystickButton1) */
        unsigned char *mb = field(gp, 0x58);
        if (mb) {
            mb[0x18] = (unsigned char)Input_GetKey(JB1, 0);
            mb[0x19] = (unsigned char)(Input_GetKeyDown(JB1, 0) || Input_GetKeyUp(JB1, 0));
        }
        /* L1 / R1 (JoystickButton4 / 5): the menu tabs */
        if (Input_GetKeyDown(JB5, 0)) tabs(root, 1);
        else if (Input_GetKeyDown(JB4, 0)) tabs(root, -1);
        /* on a slider: left / right move it a tenth (not the selection), and A does nothing (a click would set it
         * to where the cursor is, its middle) */
        int hstep = fabsf_(h) > 0.3f && fabsf_(h) >= fabsf_(v) &&
                    (axis_stepped(mh) || axis_stepped(dh));
        int click = mb && mb[0x19];
#ifdef SL_DEBUG
        if (hstep || click) Debug_Log(il2cpp_string_new(hstep ? "sl: hstep" : "sl: click"), 0);
#endif
        if ((hstep || click) && ic0) {
            void *sl = slider_at(cursor, ic0);
            if (sl) {
                if (mb) mb[0x18] = mb[0x19] = 0;
                if (hstep) {
                    float old = UIProgressBar_get_value(sl, 0), val = old + (h > 0 ? 0.1f : -0.1f);
                    UIProgressBar_set_value(sl, val < 0.0f ? 0.0f : val > 1.0f ? 1.0f : val, 0);
                    /* a slider of a few steps snaps a tenth back: then it goes to that end */
                    if (UIProgressBar_get_value(sl, 0) == old) UIProgressBar_set_value(sl, h > 0 ? 1.0f : 0.0f, 0);
                    if (UIProgressBar_get_value(sl, 0) != old) move_sound(root);
                    goto done;
                }
            }
        }
    }
    /* with nothing pushed, about 8 times a second: put the cursor on the nearest button if it is on none
     * (a screen that just opened gets a selected button, as in a console menu) */
    int look = pushed;
    if (!pushed && cursor && ic0 && (Time_get_frameCount(0) & 7) == 0) {
        /* idle: only when nothing clickable is under the cursor (a screen that just opened) is the full search
         * worth it; one NGUI raycast at the cursor's screen point says so */
        void *cam = field(cursor, 0x28);                 /* GamePadCursor.camera */
        if (cam) {
            vec3 sp = Camera_WorldToScreenPoint(cam, Transform_get_position(Component_get_transform(ic0, 0), 0), 0);
            look = !UICamera_Raycast(sp, 0) || !is_target(ray_hit());
        }
    }
    if (cursor && look) {
        int step = axis_stepped(mh) || axis_stepped(mv) || axis_stepped(dh) || axis_stepped(dv);
        int dx = 0, dy = 0;
        /* the game's vertical axes are +1 for down; world y grows upwards */
        if (pushed) { if (fabsf_(h) >= fabsf_(v)) dx = h > 0 ? 1 : -1; else dy = v > 0 ? -1 : 1; }
        else step = 0;
        vec3 pos[MAXB], ext[MAXB];
        void *coltype = type_of("UnityEngine", "Collider");
        void *cam = field(cursor, 0x28);                 /* GamePadCursor.camera */
        int n = gather(root, "UIButton", 1, pos, ext, 0, coltype, cam);
        int nb = n;   /* the plain buttons come first */
        n = gather(root, "UIEventTrigger", 0, pos, ext, n, coltype, cam);
        n = gather(root, "UIEventListener", 0, pos, ext, n, coltype, cam);   /* clicks wired up in code (e.g. the attribute rows) */
        n = gather(root, "MenuTabButton", 0, pos, ext, n, coltype, cam);     /* the pause menu's tabs */
        n = gather(root, "MapActButton", 0, pos, ext, n, coltype, cam);
        n = gather(root, "UISlider", 0, pos, ext, n, coltype, cam);           /* volume, the FPS counter switch */
        if (n > 0) {
            /* the cursor's icon (GamePadCursor.icon, +0x20) is what is drawn and where the game touches */
            void *icon = field(cursor, 0x20);
            if (!icon) goto done;
            void *ct = Component_get_transform(icon, 0);
            vec3 c = Transform_get_position(ct, 0);
            /* the button nearest the cursor, and how far the next nearest is from it */
            int cur = 0;
            float d1 = 1e30f;
            for (int i = 0; i < n; i++) {
                float ex = pos[i].x - c.x, ey = pos[i].y - c.y, d = ex * ex + ey * ey;
                if (d < d1) { d1 = d; cur = i; }
            }
            float d2 = 1e30f;
            for (int i = 0; i < n; i++) {
                if (i == cur) continue;
                float ex = pos[i].x - pos[cur].x, ey = pos[i].y - pos[cur].y, d = ex * ex + ey * ey;
                if (d > 1e-12f && d < d2) d2 = d;
            }
            int on_button = d1 < d2 * 0.16f;   /* within 40 % of the gap to the next button */
            int target = cur;
            if (!pushed && !on_button) {
                /* a screen that just opened (the cursor is on none of its buttons): its first button, the
                 * topmost (leftmost of a row), as a console menu starts */
                for (int i = 0; i < n; i++) {
                    float dy_ = pos[i].y - pos[target].y;
                    if (dy_ > 1e-4f || (dy_ > -1e-4f && pos[i].x < pos[target].x)) target = i;
                }
            }
            if (step && on_button) {
                vec3 o = pos[cur];
                float best = 1e30f, best_wide = 1e30f;
                int bi = -1, bw = -1;
                for (int i = 0; i < n; i++) {
                    float vx = pos[i].x - o.x, vy = pos[i].y - o.y;
                    float along = vx * dx + vy * dy;
                    /* sideways from the target's edge, not its centre: a full-width row (a slider) is reachable
                     * from either column */
                    float side = fabsf_(dx ? vy : vx) - (dx ? ext[i].y : ext[i].x);
                    if (side < 0.0f) side = 0.0f;
                    if (along <= 1e-6f) continue;
                    float score = along + side * 2.0f;
                    if (side <= along * 2.5f) { if (score < best) { best = score; bi = i; } }
                    else if (score < best_wide) { best_wide = score; bw = i; }
                }
                if (bi >= 0) target = bi; else if (bw >= 0) target = bw;
            }
#ifdef NAV_DEBUG
            if (step) {
                int dbgv[12] = {axis_stepped(mh), axis_stepped(mv), axis_stepped(dh), axis_stepped(dv),
                             (int)(h * 1000), (int)(v * 1000), n, cur, on_button, target,
                             (int)(d1 * 1e6f), (int)(d2 * 1e6f)};
                dbg("step", dbgv, 12);
                for (int i = 0; i < n; i++) {
                    int pv[3] = {i, (int)(pos[i].x * 1000), (int)(pos[i].y * 1000)};
                    dbg("cand", pv, 3);
                }
            }
#endif
            if (!pushed && d1 <= d2 * 0.0004f) goto done;   /* idle and already on a button: nothing to do */
            Transform_set_position(ct, pos[target], 0);
            if (step && target != cur) move_sound(root);
            float near2 = d2 < 1e29f ? d2 * 0.16f : 1e30f;
            light(root, "UIButton", 1, pos[target], near2);
            tint_area(root, target >= nb && (ext[target].x > 0.0f || ext[target].y > 0.0f), pos[target], ext[target]);
        }
    }
done:
    GamePad_ProcessCursorTouches(gp, mi);
}

/* Called instead of MainMenuController.InitChooseSaveScreen: the save list without its cloud-restore button
 * (MainMenuController.chooseSaveScreen 0x58 -> ChooseSaveScreen.cloudButton 0x30, a component). */
void save_hook(void *mmc, void *mi) {
    MainMenuController_InitChooseSaveScreen(mmc, mi);
    void *css = field(mmc, 0x58);
    void *cb = css ? field(css, 0x30) : 0;
    void *go = cb ? Component_get_gameObject(cb, 0) : 0;
    if (go) GameObject_SetActive(go, 0, 0);
}

/* Called by MainController.Update instead of Input.GetKeyDown(Escape), its "system back button" (Android's Back):
 * also true when the pad's menu "click" button went down this frame while the menu cursor is shown. The game reads
 * the pad by Xbox position and the launcher puts the RG353V's bottom B at the Xbox A position, so menus swap the
 * game's two menu buttons: GamePad.ProcessCursorTouches clicks with menuBackButton (+0x58, the right-hand A; patch
 * 0x17beac0) and this goes back with menuClickButton (+0x50, the bottom B), as everywhere on this console. In play
 * B keeps its own action (this needs the menu cursor). */
int back_hook(int key, void *mi) {
    if (Input_GetKeyDown(key, mi)) return 1;
    void *gp = GamePad_get_Instance(0);
    if (!gp || !GamePad_get_isCursorActive(gp, 0)) return 0;
    unsigned char *b = field(gp, 0x50);
    return b && b[0x18] && b[0x19];                     /* GamepadButton.isDown and stateChanged */
}

/* ---------------- the FPS counter (the game's own FPSCounter, a debug feature) -------------------------------
 * Its on/off switch takes the place of Options > Graphics Settings > "Resolution scaling" (a slider that cannot
 * do anything on a 480-line screen: the game never renders below 480 lines): left Off, right On. The choice is
 * kept in PlayerPrefs (PortFPSCounter) and put into DebugSettings.fpsCounter (a static, +0x30) whenever a level's
 * UIOverlay makes its counter. */

SEC2 static int str_starts(void *s, const char *p) {          /* an Il2CppString (length +0x10, UTF-16 +0x14) */
    if (!s) return 0;
    int len = *(int *)((char *)s + 0x10);
    unsigned short *c = (unsigned short *)((char *)s + 0x14);
    for (int i = 0; p[i]; i++) if (i >= len || c[i] != (unsigned char)p[i]) return 0;
    return 1;
}

SEC2 static int fps_pref(void) { return PlayerPrefs_GetInt(il2cpp_string_new("PortFPSCounter"), 0, 0); }

SEC2 static void fps_static(int on) {
    void *k = find_class("DebugSettings");
    char *st = k ? *(char **)((char *)k + 0xb8) : 0;     /* Il2CppClass.static_fields */
    if (st) st[0x30] = (char)on;                          /* DebugSettings.fpsCounter */
}

/* every FPSCounter shown or hidden at once */
SEC2 __attribute__((noinline)) static void fps_apply(int on) {
    fps_static(on);
    /* a level's counter is made hidden when the switch was Off, and FindObjectsOfType does not see hidden
     * objects: it is reached through its UIOverlay (UIOverlay.fpsCounter, +0x188) */
    void *arr = find_all(0, find_class("UIOverlay"));
    long cnt = arr ? *(long *)((char *)arr + 0x18) : 0;
    for (long i = 0; i < cnt; i++) {
        void *ov = ((void **)((char *)arr + 0x20))[i];
        void *fc = ov ? field(ov, 0x188) : 0;
        void *go = fc ? Component_get_gameObject(fc, 0) : 0;
        if (go) GameObject_SetActive(go, on, 0);
    }
}

/* UIOverlay.Awake makes a level's counter and shows it if DebugSettings.fpsCounter: the saved choice goes there
 * first */
SEC2 void *fps_create_hook(void *parent, void *font, void *mi) {
    fps_static(fps_pref());
    return FPSCounter_CreateFPSCounter(parent, font, mi);
}

SEC2 static void gfx_labels(void *dlg, int on) {
    void *slider = field(dlg, 0x98), *value = field(dlg, 0xa0);
    if (slider) UIProgressBar_set_value(slider, on ? 1.0f : 0.0f, 0);
    if (value) UILabel_set_text(value, il2cpp_string_new(on ? "On" : "Off"), 0);
}

/* Graphics Settings opened (or reset): the first row becomes the FPS counter switch */
/* ---------------- the pause menu's tab names: bigger and clearer ----------------------------------------------
 * MenuController.UpdateTabButtons sets each tab through MenuTabButton.SetState, which colours and places the tab's
 * name (title, a UILabel, +0x28); after it the name is drawn 1.3 times as big (once: its z scale is set to ZBIG as
 * the mark), a quarter brighter, with a dark outline. */
#define ZBIG 1.03125f
SEC2 void tab_state_hook(void *tab, int state, void *mi) {
    MenuTabButton_SetState(tab, state, mi);
    void *l = tab ? field(tab, 0x28) : 0;
    if (!l) return;
    void *t = Component_get_transform(l, 0);
    vec3 sc = Transform_get_localScale(t, 0);
#ifdef TAB_DEBUG
    { int dv[4] = {state, (int)(sc.x * 1000), (int)(sc.y * 1000), (int)(sc.z * 1000)}; dbg("tab", dv, 4); }
    Debug_Log(Object_get_name(Component_get_gameObject(l, 0), 0), 0);
#endif
    if (sc.z != ZBIG) {                               /* (whatever its own z scale: flat UI does not use it) */
        /* a bigger font, free to grow past the label's anchored box (a bigger scale would be cancelled by the
         * anchors: the box shrinks by as much and the text shrinks to fit it) */
        sc.z = ZBIG;
        Transform_set_localScale(t, sc, 0);
        UILabel_set_overflowMethod(l, 2, 0);              /* UILabel.Overflow.ResizeFreely */
        UILabel_set_fontSize(l, UILabel_get_fontSize(l, 0) * 7 / 5, 0);
        color k = {0.0f, 0.0f, 0.0f, 0.85f};
        UILabel_set_effectColor(l, k, 0);
        UILabel_set_effectStyle(l, 2, 0);                 /* UILabel.Effect.Outline */
    }
    color c = UIWidget_get_color(l, 0);
    c.r = c.r * 1.25f > 1.0f ? 1.0f : c.r * 1.25f;
    c.g = c.g * 1.25f > 1.0f ? 1.0f : c.g * 1.25f;
    c.b = c.b * 1.25f > 1.0f ? 1.0f : c.b * 1.25f;
    UIWidget_set_color(l, c, 0);
}

/* ---------------- the frame rate: 60 (the game's) or 30 --------------------------------------------------------
 * Kept in PlayerPrefs (PortFrameRate, 60 by default) and given to Unity as Application.targetFrameRate, which
 * ua_host paces by. Its switch takes the place of Graphics Settings > Texture Quality (Medium -> 30, High -> 60;
 * the textures stay as they are). */
SEC2 static int fr_pref(void) {
    return PlayerPrefs_GetInt(il2cpp_string_new("PortFrameRate"), 60, 0) == 30 ? 30 : 60;
}

/* the row's two boxes (GraphicsSettingsDialog.fullTextureQualityWidget +0xa8 = 60, half +0xb0 = 30; each
 * QualityWidget's checkmark +0x18) show the choice */
SEC2 __attribute__((noinline)) static void fr_checks(void *dlg) {
    int r = fr_pref();
    for (int i = 0; i < 2; i++) {
        void *w = field(dlg, i ? 0xb0 : 0xa8);
        void *cm = w ? field(w, 0x18) : 0;
        void *go = cm ? Component_get_gameObject(cm, 0) : 0;
        if (go) GameObject_SetActive(go, i ? r == 30 : r == 60, 0);
    }
}

SEC2 __attribute__((noinline)) static void fr_set(void *dlg, int fps) {
    PlayerPrefs_SetInt(il2cpp_string_new("PortFrameRate"), fps, 0);
    PlayerPrefs_Save(0);
    Application_set_targetFrameRate(fps, 0);
    if (dlg) fr_checks(dlg);
}

/* in place of OnFullTextureQualitySelected / OnHalfTextureQualitySelected */
SEC2 void fr60_hook(void *dlg, void *mi) { (void)mi; fr_set(dlg, 60); }
SEC2 void fr30_hook(void *dlg, void *mi) { (void)mi; fr_set(dlg, 30); }

/* UpdateCheckmarks (after Init and the shader quality boxes), then the frame-rate boxes over its texture ones */
SEC2 void checks_hook(void *dlg, void *mi) {
    GraphicsSettingsDialog_UpdateCheckmarks(dlg, mi);
    fr_checks(dlg);
}

/* MainController.SetDefaultTargetFrameRate's Application.targetFrameRate = 60: the saved choice instead */
SEC2 void frame_rate_hook(int fps, void *mi) {
    Application_set_targetFrameRate(fr_pref() == 30 ? 30 : fps, mi);
}

/* Reset to Defaults: the port's two settings too (FPS counter off, 60 fps), then the dialog as on opening */
SEC2 void gfx_reset_hook(void *dlg, void *mi) {
    PlayerPrefs_SetInt(il2cpp_string_new("PortFPSCounter"), 0, 0);
    fps_apply(0);
    fr_set(0, 60);
    gfx_init_hook(dlg, mi);
}

/* the Shader Quality rows (best / bestPerformance / bestest: +0xb8, +0xc0, +0xc8, QualityWidgets: title +0x10,
 * checkmark +0x18) hidden: each row's root is the first parent of its checkmark that also holds its title; if that
 * parent holds the frame-rate row too (+0xa8's checkmark), only the title and the checkmark's box are hidden */
SEC2 __attribute__((noinline)) static void hide_shader_rows(void *dlg) {
    void *keep = field(dlg, 0xa8);
    void *kc = keep ? field(keep, 0x18) : 0;
    void *kt = kc ? Component_get_transform(kc, 0) : 0;
    for (unsigned off = 0xb8; off <= 0xc8; off += 8) {
        void *w = field(dlg, off);
        void *ti = w ? field(w, 0x10) : 0, *cm = w ? field(w, 0x18) : 0;
        if (!ti || !cm) continue;
        void *tt = Component_get_transform(ti, 0);
        void *r = Transform_get_parent(Component_get_transform(cm, 0), 0);
        while (r && !Transform_IsChildOf(tt, r, 0)) r = Transform_get_parent(r, 0);
        if (r && !(kt && Transform_IsChildOf(kt, r, 0))) {
            GameObject_SetActive(Component_get_gameObject(r, 0), 0, 0);
        } else {
            GameObject_SetActive(Component_get_gameObject(ti, 0), 0, 0);
            void *box = Transform_get_parent(Component_get_transform(cm, 0), 0);
            GameObject_SetActive(Component_get_gameObject(box ? box : Component_get_transform(cm, 0), 0), 0, 0);
        }
    }
}

SEC2 void gfx_init_hook(void *dlg, void *mi) {
    GraphicsSettingsDialog_Init(dlg, mi);
    hide_shader_rows(dlg);
    /* its labels are still inactive here (the dialog is shown after Init) */
    void *arr = Component_GetComponentsInChildrenAll(dlg, type_of("", "UILabel"), 1, 0);
    if (arr) {
        long cnt = *(long *)((char *)arr + 0x18);
        void **items = (void **)((char *)arr + 0x20);
        for (long i = 0; i < cnt; i++) {
            void *t = items[i] ? UILabel_get_text(items[i], 0) : 0;
            const char *to = str_starts(t, "Resolution") ? "FPS Counter"
                           : str_starts(t, "Lower value") ? "Shows the frame rate in the top left corner."
                           : str_starts(t, "Texture Quality") ? "Frame Rate"
                           : str_starts(t, "Higher texture") ? "60 is smoother; 30 is steady in big fights and runs cooler."
                           : str_starts(t, "Medium") ? "30"
                           : str_starts(t, "High") ? "60" : 0;
            if (str_starts(t, "Shader Quality") || str_starts(t, "Optimize for")) {
                GameObject_SetActive(Component_get_gameObject(items[i], 0), 0, 0);
                continue;
            }
            if (!to) continue;
            /* its LocalizedLabel would put the old text back when shown */
            void *ll = Component_GetComponent(items[i], type_of("", "LocalizedLabel"), 0);
            if (ll) Behaviour_set_enabled(ll, 0, 0);
            UILabel_set_text(items[i], il2cpp_string_new(to), 0);
        }
    }
    gfx_labels(dlg, fps_pref());
    fr_checks(dlg);
}

/* the switch moved (in place of OnResolutionScaleChanged, which set the render scale): Off or On, kept */
SEC2 void gfx_changed_hook(void *dlg, void *mi) {
    void *slider = field(dlg, 0x98);
    if (!slider) return;
    float v = UIProgressBar_get_value(slider, 0);
    int pref = fps_pref();
    /* the ends are Off and On; anything between (a step of the d-pad, a tap) switches it */
    int on = v <= 0.0f ? 0 : v >= 1.0f ? 1 : !pref;
    if (v != (float)on) { UIProgressBar_set_value(slider, on ? 1.0f : 0.0f, 0); return; }   /* calls back */
    void *value = field(dlg, 0xa0);
    if (value) UILabel_set_text(value, il2cpp_string_new(on ? "On" : "Off"), 0);
    if (on != pref) {
        PlayerPrefs_SetInt(il2cpp_string_new("PortFPSCounter"), on, 0);
        PlayerPrefs_Save(0);
        fps_apply(on);
    }
}
