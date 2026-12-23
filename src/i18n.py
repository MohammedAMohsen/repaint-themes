# i18n.py — Repaint's two languages, Arabic and English. "auto" follows the system language.
import locale, os

STRINGS = {
    'app_name': ('Repaint', 'Repaint'),
    'search': ('ابحث عن ثيم', 'Search themes'),
    'f_all': ('الكل', 'All'),
    'f_fav': ('المفضلة', 'Favorites'),
    'f_eye': ('مريحة للعين', 'Easy on the eyes'),
    'f_warm': ('دافئة', 'Warm'),
    'f_cool': ('باردة', 'Cool'),
    'f_neutral': ('محايدة', 'Neutral'),
    'filter_tip': ('التصفية', 'Filter'),
    'sort_tip': ('الترتيب', 'Sort'),
    's_family': ('العائلات', 'Families'),
    's_dark': ('الأغمق أولاً', 'Darkest first'),
    's_calm': ('الأهدأ أولاً', 'Calmest first'),
    's_name': ('الاسم', 'Name'),
    'compare_btn': ('قارن المفضلة (%d)', 'Compare favorites (%d)'),
    'compare_need': ('ميّز ثيمين على الأقل بالنجمة لتقارن بينهما', 'Star at least two themes to compare them'),
    'compare_title': ('قارن المفضلة', 'Compare favorites'),
    'compare_back': ('عودة للمعاينة', 'Back to preview'),
    'compare_hint': ('اضغط على معاينة لاختيارها. ميّز من ٢ إلى ٤ ثيمات بالنجمة لتقارنها هنا.',
                     'Click a preview to choose it. Star 2 to 4 themes in the list to compare them here.'),
    'compare_latest': ('تظهر آخر ٤ ثيمات أضفتها للمفضلة.', 'Showing the last 4 themes you starred.'),
    'compare_pick': ('اختر هذا الثيم', 'Choose this theme'),
    'p_light': ('الوضع الفاتح', 'Light style'),
    'p_light_desc': ('شكل الثيم حين يكون النظام على الوضع الفاتح. تجده أيضاً بجانب «فاتح» فوق المعاينة، ولا يُطبَّق إلا مع «تطبيق».',
                     'How the theme looks when the system uses light style. Also next to “Light” above the preview; applied only with Apply.'),
    'light_look': ('شكل الوضع الفاتح', 'Light style look'),
    'look_pure_sub': ('أسطح Ubuntu البيضاء مع اللون المميز', 'Ubuntu’s white surfaces with the accent'),
    'look_theme_sub': ('النسخة الفاتحة من الثيم نفسه', 'The theme’s own light version'),
    'look_official': ('بألوان الثيم · نسخته الرسمية %s', 'Theme colors · official %s'),
    'look_made': ('بألوان الثيم · من ألوانه', 'Theme colors · made from its colors'),
    'preview_only': ('معاينة فقط — يُطبَّق مع الثيم حين تضغط «تطبيق».', 'Preview only — applied with the theme when you press Apply.'),
    'applied_btn': ('مطبّق', 'Applied'),
    'applied_tip': ('ما تراه هو ما على جهازك الآن', 'What you see is what your system has now'),
    'apply_tip': ('طبّق ما تراه على جهازك', 'Put what you see on your system'),
    'preview_colors': ('ألوان المعاينة', 'Preview colors'),
    'chips_sub': ('اضغط على لون لنسخ قيمته', 'Click a color to copy its value'),
    'chip_tip': ('%s  %s — اضغط للنسخ', '%s  %s — click to copy'),
    'copy_vscode': ('انسخ اسم الثيم لتبحث عنه في VS Code', 'Copy the theme name to search for it in VS Code'),
    'copied': ('نُسخ «%s»', 'Copied “%s”'),
    'reopen': ('فُتحت قبل هذا التغيير فتعرض الثيم السابق حتى تغلقها وتفتحها من جديد: %s',
               'Opened before this change, these keep the previous theme until you close and reopen them: %s'),
    'list_sep': ('، ', ', '),
    'files_auto': ('(تطبيق «الملفات» يتجدد وحده حين تُغلق كل نوافذه)', '(Files refreshes by itself once all its windows are closed)'),
    'files_now': ('أعد تشغيل «الملفات» الآن', 'Restart Files now'),
    'files_busy': ('«الملفات» ينسخ أو ينقل ملفات الآن، فلم يُعَد تشغيله. سيتجدد وحده بعد انتهائه.', 'Files is copying or moving files right now, so it was not restarted. It will refresh by itself afterwards.'),
    'ok': ('حسناً', 'OK'),
    'colors_sub': ('اضغط على لون لتغييره', 'Click a color to change it'),
    'l_pure': ('أبيض نقي', 'Pure white'),
    'l_pure_sub': ('أسطح Ubuntu البيضاء كما هي، مع اللون المميز من الثيم', 'Ubuntu’s white surfaces, with the theme’s accent'),
    'l_theme': ('بألوان الثيم', 'Theme colors'),
    'l_theme_sub': ('النسخة الفاتحة من الثيم نفسه: الرسمية إن وُجدت، وإلا تُصنع من ألوانه',
                    'The theme’s own light version: the official one when it exists, otherwise made from its colors'),
    'l_applied': ('طُبّق الوضع الفاتح الجديد على «%s»', 'New light style applied to “%s”'),
    'light_official': ('نسخة فاتحة رسمية: %s', 'Official light version: %s'),
    'light_made': ('نسخة فاتحة من ألوانه', 'Light version made from its colors'),
    'light_pure': ('أبيض نقي مع لونه المميز', 'Pure white with its accent'),
    'wp_accent_short': ('اللون المميز', 'Accent'),
    'wp_auto_short': ('حدّثه تلقائياً مع الخلفية', 'Follow the wallpaper'),
    'section_themes': ('الثيمات', 'Themes'),
    'from_wallpaper': ('من خلفيتك', 'From your wallpaper'),
    'from_wallpaper_sub': ('ألوان مأخوذة من صورة سطح المكتب', 'Colors taken from your desktop picture'),
    'wallpaper_desc': ('ألوان مأخوذة من صورة خلفية سطح المكتب.', 'Colors taken from your desktop wallpaper.'),
    'custom': ('ثيم خاص', 'Custom theme'),
    'custom_sub': ('اختر ثلاثة ألوان بنفسك', 'Pick three colors yourself'),
    'custom_desc': ('ثيم خاص صنعته بنفسك.', 'A custom theme you made.'),
    'custom_default_name': ('ثيمي', 'My theme'),
    'warm': ('دافئ', 'Warm'),
    'cool': ('بارد', 'Cool'),
    'neutral': ('محايد', 'Neutral'),
    'eye': ('مريح للعين', 'Easy on the eyes'),
    'applied': ('مطبّق الآن', 'Applied now'),
    'apply': ('تطبيق', 'Apply'),
    'applying': ('جارٍ التطبيق…', 'Applying…'),
    'preview_dark': ('داكن', 'Dark'),
    'preview_light': ('فاتح', 'Light'),
    'preview_tip': ('معاينة فقط — لا يتغير شيء حتى تضغط «تطبيق»', 'Preview only — nothing changes until you press Apply'),
    'toast_applied': ('طُبّق «%s»', 'Applied “%s”'),
    'toast_applied_wp_off': ('طُبّق «%s» وأُوقف الثيم التلقائي من الخلفية', 'Applied “%s” and turned off the automatic wallpaper theme'),
    'undo': ('تراجع', 'Undo'),
    'toast_restored': ('عاد الثيم السابق «%s»', 'Back to the previous theme “%s”'),
    'error_title': ('تعذّر التطبيق', 'Could not apply'),
    'error_body': ('هذه رسالة الأداة:', 'The tool said:'),
    'close': ('إغلاق', 'Close'),
    'no_tool': ('لم أجد الأمر repaint. أعد تثبيت Repaint.', 'The repaint command is missing. Install Repaint again.'),
    'notice_title': ('خطوة أخيرة لقوائم النظام', 'One more step for the system menus'),
    'notice_relogin': ('طُبّق الثيم على التطبيقات. لتتلوّن قوائم النظام أيضاً سجّل خروجك وادخل مرة واحدة، ثم طبّق الثيم من جديد.',
                       'The theme is on your apps. For the system menus too, log out and back in once, then apply the theme again.'),
    'notice_no_ut': ('طُبّق الثيم على التطبيقات. لتتلوّن قوائم النظام ثبّت إضافة User Themes من الطرفية:\n\nsudo apt install %s\n\nثم سجّل خروجك وادخل وطبّق الثيم من جديد.',
                     'The theme is on your apps. For the system menus too, install the User Themes extension in a terminal:\n\nsudo apt install %s\n\nthen log out and in, and apply the theme again.'),
    'about_star': ('ضع نجمة للمشروع على GitHub', 'Star the project on GitHub'),
    'about_built_on': ('مبني على', 'Built on'),
    'about_terms': ('شروط إضافية', 'Additional terms'),
    'about_terms_text': ('إلى جانب رخصة GPL-3.0 (المادة 7): أبقِ اسم Mohammed Mohsen ورابط المشروع في نافذة «حول» وفي توثيق أي نسخة؛ ولا تقدّم نسخة معدّلة على أنها Repaint الأصلي، وأعطها اسماً وأيقونة ومعرّفاً خاصاً بها. التحسينات مرحّب بها عبر طلبات الدمج في المشروع الأصلي.',
                         'Alongside the GPL-3.0 (section 7): keep the name Mohammed Mohsen and the project link in the About window and in the documentation of any copy; do not present a modified version as the original Repaint, and give it its own name, icon and app ID. Improvements are welcome as pull requests to the original project.'),
    'about_yaru_text': ('يعيد Repaint تلوين ثيم Yaru الخاص بـ Ubuntu على جهازك. Yaru من مجتمع Ubuntu ويُستخدم وفق رخصه الخاصة. Repaint مشروع مستقل لا تتبناه Canonical، وUbuntu علامة تجارية مسجلة لـ Canonical Ltd.',
                        "Repaint recolors Ubuntu's Yaru theme on your computer. Yaru is made by the Ubuntu community and used under its own licenses. Repaint is an independent project, not endorsed by Canonical; Ubuntu is a registered trademark of Canonical Ltd."),
    'vscode': ('في VS Code ابحث عن: %s', 'In VS Code, search for: %s'),
    'colors': ('الألوان', 'Colors'),
    'c_bg': ('الخلفية', 'Background'),
    'c_fg': ('النص', 'Text'),
    'c_ac': ('اللون المميز', 'Accent'),
    'c_red': ('الحذف', 'Delete'),
    'name': ('الاسم', 'Name'),
    'wp_accents': ('اختر اللون المميز من صورتك', 'Pick the accent from your picture'),
    'wp_auto': ('حدّث الثيم تلقائياً عند تغيير الخلفية', 'Update the theme when the wallpaper changes'),
    'wp_auto_sub': ('يعمل بصمت ولا يستهلك شيئاً حتى تتغير الصورة', 'Runs quietly and uses nothing until the picture changes'),
    'wp_none': ('لم أجد صورة الخلفية', 'No wallpaper picture found'),
    'wp_none_sub': ('اختر صورة خلفية من الإعدادات ثم افتح هذه الصفحة مجدداً.', 'Choose a wallpaper in Settings, then open this page again.'),
    'wp_bad': ('تعذّرت قراءة صورة الخلفية', 'Could not read the wallpaper picture'),
    'wp_file': ('الصورة: %s', 'Picture: %s'),
    'wp_on': ('التحديث التلقائي مع الخلفية مفعّل', 'Following the wallpaper is on'),
    'wp_off': ('التحديث التلقائي مع الخلفية متوقف', 'Following the wallpaper is off'),
    'wp_auto_sub_on': ('يعمل الآن: كل خلفية جديدة تصنع ثيماً جديداً. التطبيقات المفتوحة تأخذه حين تعيد فتحها.',
                       'On now: every new wallpaper makes a new theme. Open apps take it when you reopen them.'),
    'wp_auto_sub_saved': ('محفوظ — يعمل حين يكون «من خلفيتك» هو الثيم المطبّق', 'Saved — works while “From your wallpaper” is the applied theme'),
    'wp_auto_sub_off': ('حين تفعّله يتبدّل الثيم مع كل خلفية جديدة', 'When on, the theme follows every new wallpaper'),
    'auto_badge': ('تلقائي', 'automatic'),
    'menu_prefs': ('الإعدادات', 'Preferences'),
    'menu_about': ('حول التطبيق', 'About'),
    'p_auto': ('تلقائي', 'Automatic'),
    'p_sync': ('اتبع الوضع الداكن والفاتح', 'Follow dark and light style'),
    'p_sync_sub': ('عند تبديل النمط من الإعدادات السريعة يتبدل الثيم معه', 'When you switch style in Quick Settings, the theme follows'),
    'p_lang': ('اللغة', 'Language'),
    'p_app': ('هذا التطبيق', 'This app'),
    'p_look': ('مظهر التطبيق', 'App appearance'),
    'p_look_sub': ('لنافذة هذا التطبيق فقط، لا يغيّر النظام ولا المعاينة', 'For this app’s window only; the system and the preview stay as they are'),
    'p_look_system': ('حسب النظام', 'Follow system'),
    'p_look_light': ('فاتح', 'Light'),
    'p_look_dark': ('داكن', 'Dark'),
    'p_lang_auto': ('حسب النظام', 'System'),
    'p_reset_group': ('الإرجاع', 'Restore'),
    'p_reset': ('إرجاع Ubuntu الأصلي', 'Restore original Ubuntu'),
    'p_reset_sub': ('يحذف كل ما أضافته الأداة ويعيد ثيم Ubuntu', 'Removes everything the tool added and brings back the Ubuntu theme'),
    'p_reset_btn': ('إرجاع', 'Restore'),
    'reset_q': ('إرجاع Ubuntu الأصلي؟', 'Restore original Ubuntu?'),
    'reset_body': ('ستُحذف الثيمات المولّدة والأيقونات الملونة وألوان الطرفية، وتتوقف الخدمات التلقائية. يبقى هذا التطبيق مثبتاً.',
                   'Generated themes, colored icons and terminal colors are removed, and the automatic services stop. This app stays installed.'),
    'cancel': ('إلغاء', 'Cancel'),
    'reset_done': ('عاد Ubuntu الأصلي. سجّل خروجك ثم ادخل، ثم اختر أي دائرة لون في Appearance.',
                   'Original Ubuntu is back. Log out and in, then pick any color dot in Appearance.'),
    'lang_restart': ('تغيرت اللغة', 'Language changed'),
    'about_comment': ('ثيمات ألوان لـ Ubuntu، داكنة وفاتحة، مبنية على Yaru', 'Color themes for Ubuntu, dark and light, built on Yaru'),
    'done': ('تم', 'Done'),
    'count': ('%d ثيماً', '%d themes'),
    'empty': ('لا نتائج', 'No results'),
    'fav_add': ('أضف للمفضلة', 'Add to favorites'),
}

_lang = 'ar'


def system_lang():
    for var in ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG'):
        v = os.environ.get(var, '')
        if v:
            return 'ar' if v.lower().startswith('ar') else 'en'
    try:
        v = locale.getlocale()[0] or ''
    except Exception:
        v = ''
    return 'ar' if v.lower().startswith('ar') else 'en'


def set_lang(choice):
    """choice: 'auto', 'ar' or 'en'."""
    global _lang
    _lang = system_lang() if choice not in ('ar', 'en') else choice
    return _lang


def lang():
    return _lang


def rtl():
    return _lang == 'ar'


def _(key):
    pair = STRINGS.get(key)
    if not pair:
        return key
    return pair[0] if _lang == 'ar' else pair[1]


def themes_count(n):
    """“2 themes” with Arabic's dual and plural."""
    if n == 0:
        return _('empty')
    if _lang != 'ar':
        return '1 theme' if n == 1 else '%d themes' % n
    if n <= 2:
        return ('ثيم واحد', 'ثيمان')[n - 1]
    return '%d ثيمات' % n if n <= 10 else '%d ثيماً' % n


def desc(t):
    """A theme's description in the current language."""
    if t.get('id') == 'wallpaper':
        return _('wallpaper_desc')
    if t.get('id') == 'custom':
        return _('custom_desc')
    return t.get('ar', '') if _lang == 'ar' else t.get('en', t.get('ar', ''))
