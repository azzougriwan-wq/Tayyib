"""Parcours de bout en bout : mise en page, stockage, réseau, géolocalisation, minuit, XSS, résultats vides,
statuts échus, prix sans source, retour arrière / actualisation / partage, clavier, consentement, contribution."""
import datetime as dt
import re

import pytest

VIEWPORTS = [(320, 640), (390, 844), (430, 932), (768, 1024), (1024, 768), (1440, 900), (1920, 1080)]
PAGES = ["", "carte/", "recherche/?q=couscous", "decouvrir/", "on-mange-quoi/", "budget/", "comparer/", "favoris/",
         "reglages/", "plus/", "proposer/", "nouveautes/", "halal/paris/", "halal/boucheries/", "transparence/"]
DENY_GEO = """navigator.geolocation.getCurrentPosition = function (ok, err) { setTimeout(function () { err && err({ code: 1, message: 'refus' }); }, 10); };
navigator.geolocation.watchPosition = function (ok, err) { setTimeout(function () { err && err({ code: 1, message: 'refus' }); }, 10); return 1; };"""


def open_page(ctx, base, path, wait="networkidle"):
    p = ctx.new_page()
    p.goto(base + path, wait_until=wait)
    return p


# ---------------------------------------------------------------- mise en page, 7 largeurs

@pytest.mark.parametrize("w,h", VIEWPORTS, ids=["%d" % v[0] for v in VIEWPORTS])
def test_layout(ctx, server, w, h):
    """Pas de défilement horizontal, un h1, une navigation visible, aucune erreur JavaScript."""
    problems = []
    for path in PAGES:
        p = ctx.new_page()
        p.set_viewport_size({"width": w, "height": h})
        p.goto(server + path, wait_until="networkidle")
        over = p.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        if over > 1:
            offenders = p.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => {
              const r = e.getBoundingClientRect();
              return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1)
                && !e.closest('.cmp-wrap, .chips, .leaflet-container, .sr, .sr-only, .skip');
            }).slice(0, 12).map(e => e.tagName + '#' + e.id + '.' + String(e.className))""")
            problems.append("%s : débordement de %d px (%s)" % (path, over, offenders))
        if p.locator("h1").count() < 1:
            problems.append("%s : pas de h1" % path)
        nav = p.locator("nav.p-nav")
        if nav.count() and not nav.first.is_visible():
            problems.append("%s : navigation principale invisible" % path)
        if not nav.count() and path != "carte/":
            problems.append("%s : navigation principale absente" % path)
        p.close()
    assert not ctx._errors, ctx._errors[:3]
    assert not problems, problems


def test_mobile_nav_has_five_entries(ctx, server):
    p = open_page(ctx, server, "plats/")
    links = p.locator("nav.p-nav a")
    assert links.count() == 5 and all(links.nth(i).is_visible() for i in range(5))
    box = p.locator("nav.p-nav").bounding_box()
    assert box["y"] > 600, "la barre de navigation mobile doit être en bas de l'écran"


# ---------------------------------------------------------------- stockage

def test_storage_blocked_no_false_success(ctx, server, pages):
    ctx.add_init_script("Object.defineProperty(window, 'localStorage', { get: function () { throw new Error('bloqué'); } });")
    p = open_page(ctx, server, pages["e2e-nuit"])
    assert "Mode temporaire" in p.locator("#storeNotice").inner_text()
    p.locator("[data-fav]").first.click()
    msg = p.locator("#t-toast").inner_text()
    assert "pour cette visite seulement" in msg and "enregistr" in msg, msg
    p.goto(server + "favoris/", wait_until="networkidle")
    assert "Mode temporaire" in p.locator("#storeNotice").inner_text()


def test_storage_corrupted_is_cleared_and_reported(ctx, server):
    ctx.add_init_script("try { localStorage.setItem('tayyib.favs', '{pas du json'); } catch (e) {}")
    p = open_page(ctx, server, "favoris/")
    assert "illisible" in p.locator("#storeNotice").inner_text()
    # la valeur corrompue a été effacée (l'init script la réécrit à chaque chargement : on lit avant)
    assert p.evaluate("localStorage.getItem('tayyib.favs')") is None


def test_no_storage_mode(ctx, server, pages):
    p = open_page(ctx, server, "reglages/")
    p.on("dialog", lambda d: d.accept())
    p.locator("#noStore").check()
    assert "désactivé à votre demande" in p.locator("#storeState").inner_text()
    p.goto(server + pages["e2e-nuit"], wait_until="networkidle")
    p.locator("[data-fav]").first.click()
    assert "pour cette visite seulement" in p.locator("#t-toast").inner_text()
    assert p.evaluate("Object.keys(localStorage).filter(function (k) { return k !== 'tayyib.nostore'; }).length") == 0


# ---------------------------------------------------------------- réseau

def test_network_failure_shows_message(ctx, server):
    ctx.route("**/data/restaurants.json", lambda r: r.abort())
    for path in ("on-mange-quoi/", "recherche/?q=couscous", "budget/"):
        p = open_page(ctx, server, path)
        txt = p.locator("main").inner_text()
        assert re.search(r"(impossible|indisponible|réessayez|connexion)", txt, re.I), (path, txt[-300:])
        p.close()


def test_slow_network_then_results(ctx, server):
    import time

    def slow(r):
        time.sleep(2)
        r.continue_()
    ctx.route("**/data/restaurants.json", slow)
    p = open_page(ctx, server, "recherche/?q=couscous", wait="domcontentloaded")
    p.wait_for_selector("#rResults h2.h-sub", timeout=15000)
    assert re.search(r"\d+ adresses?", p.locator("#rResults h2.h-sub").inner_text())


# ---------------------------------------------------------------- géolocalisation refusée : jamais d'élargissement

def test_search_near_me_refused_does_not_widen(ctx, server):
    ctx.add_init_script(DENY_GEO)
    p = open_page(ctx, server, "recherche/?q=couscous%20autour%20de%20moi")
    p.wait_for_selector("#rResults h2.h-sub")
    assert "Aucune adresse" in p.locator("#rResults h2.h-sub").inner_text()
    assert "Position indisponible" in p.locator("#rResults").inner_text()
    assert "position indisponible" in p.locator("#rChips").inner_text()


def test_alerts_near_me_refused_keeps_zone(ctx, server):
    ctx.add_init_script(DENY_GEO)
    p = open_page(ctx, server, "nouveautes/")
    p.locator("#alerts [name=on]").check()
    p.wait_for_timeout(300)
    p.select_option("#alerts [name=zone]", "near")
    p.wait_for_timeout(500)
    assert "Position refusée" in p.locator("#alertErr").inner_text()
    s = p.evaluate("JSON.parse(localStorage.getItem('tayyib.alerts') || 'null')")
    assert s is None or s.get("zone") != "near", s
    assert p.locator("#alerts [name=zone]").input_value() != "near"


def test_omq_near_me_refused(ctx, server):
    ctx.add_init_script(DENY_GEO)
    p = open_page(ctx, server, "on-mange-quoi/")
    p.select_option("#eat [name=where]", "near")
    p.locator("#eat [type=submit]").click()
    p.wait_for_timeout(300)
    assert "Position indisponible" in p.locator("#eatResult").inner_text()
    assert p.locator("#eatResult .rcard, #eatResult .card").count() == 0


# ---------------------------------------------------------------- minuit (horloge simulée)

@pytest.mark.parametrize("when,open_", [("2027-01-12T23:59:00+01:00", True), ("2027-01-13T00:30:00+01:00", True),
                                         ("2027-01-13T02:01:00+01:00", False), ("2027-01-13T17:59:00+01:00", False)])
def test_midnight_crossing(ctx, server, when, open_):
    p = ctx.new_page()
    p.clock.install(time=dt.datetime.fromisoformat(when))
    p.goto(server + "recherche/?q=ouvert%20maintenant%20libanais", wait_until="networkidle")
    p.wait_for_selector("#rResults h2.h-sub")
    txt = p.locator("#rResults").inner_text()
    assert ("Recette Ouvert la nuit" in txt) == open_, (when, txt[:400])


# ---------------------------------------------------------------- XSS

def test_xss_payloads_are_inert(ctx, server, pages):
    for path in (pages["e2e-xss"], "recherche/?q=Recette%20XSS", "carte/?vue=liste", "comparer/?ids=e2e-xss,e2e-nuit",
                 "recherche/?q=%3Cimg%20src%3Dx%20onerror%3Dwindow.__xss%3D9%3E"):
        p = open_page(ctx, server, path)
        p.wait_for_timeout(400)
        assert p.evaluate("window.__xss") is None, path
        assert p.locator("img[src='x']").count() == 0, path
        bad = p.evaluate("Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href')).filter(h => /^\\s*(javascript|data|vbscript):/i.test(h))")
        assert not bad, (path, bad)
        p.close()


# ---------------------------------------------------------------- résultats vides

def test_zero_results_offers_way_out(ctx, server):
    p = open_page(ctx, server, "recherche/?q=couscous%20zzqqxx%20sans%20alcool%20terrasse")
    p.wait_for_selector("#rResults h2.h-sub")
    if "Aucune adresse" in p.locator("#rResults h2.h-sub").inner_text():
        assert p.locator("#rResults [data-drop]").count() >= 1
    p2 = open_page(ctx, server, "comparer/")
    p2.wait_for_selector("#cmpResult .empty")
    assert "Aucun restaurant à comparer" in p2.locator("#cmpResult").inner_text(), "le comparateur vide doit expliquer quoi faire"


# ---------------------------------------------------------------- statuts et prix

def test_expired_certificate_not_shown_as_verified(ctx, server, pages):
    p = open_page(ctx, server, pages["e2e-echu"])
    head = p.locator("main").inner_text()
    assert "Halal certifié" not in head
    assert "Halal signalé" in head


def test_expiry_passed_after_build_is_degraded_on_display(ctx, server, pages):
    p = open_page(ctx, server, pages["e2e-bientot"])
    badge = p.locator("[data-halal-expires]").first
    assert badge.count() == 1
    assert re.search(r"Halal signalé|échu", badge.inner_text()), badge.inner_text()
    assert p.locator("[data-expiry-note]").first.is_visible()
    # aucune mention « vérifié » restante visible pour cette fiche
    shown = p.evaluate("Array.from(document.querySelectorAll('[data-verified-until]')).filter(el => !el.hidden && /vérifi/i.test(el.textContent) && !/échue/.test(el.textContent)).length")
    assert shown == 0, shown


def test_unsourced_price_not_displayed(ctx, server, pages):
    p = open_page(ctx, server, pages["e2e-prix"])
    assert "12 € par personne" not in p.locator("main").inner_text()
    p = open_page(ctx, server, pages["e2e-prixok"])
    assert "13 € par personne" in p.locator("main").inner_text()


# ---------------------------------------------------------------- retour arrière, actualisation, partage

def test_omq_state_survives_reload_and_back(ctx, server, pages):
    p = open_page(ctx, server, "on-mange-quoi/")
    p.select_option("#eat [name=budget]", "10-15")
    p.locator("#eat details summary").first.click()
    p.locator("#eat [name=noalc]").check()
    p.locator("#eat [type=submit]").click()
    p.wait_for_timeout(400)
    assert "budget=10-15" in p.url and "noalc=on" in p.url
    p.reload(wait_until="networkidle")
    assert p.locator("#eat [name=budget]").input_value() == "10-15" and p.locator("#eat [name=noalc]").is_checked()
    assert p.locator("#eatResult").inner_text().strip()
    p.goto(server + pages["e2e-nuit"], wait_until="networkidle")
    p.go_back(wait_until="networkidle")
    assert p.locator("#eat [name=budget]").input_value() == "10-15"


def test_budget_state_in_url(ctx, server):
    p = open_page(ctx, server, "budget/")
    p.locator("#budget [name=tranche][value='15-20']").check()
    p.wait_for_timeout(300)
    assert "tranche=15-20" in p.url
    p.reload(wait_until="networkidle")
    assert p.locator("#budget [name=tranche][value='15-20']").is_checked()


def test_search_dropped_filter_survives_reload_and_share_has_no_position(ctx, server):
    p = open_page(ctx, server, "recherche/?q=couscous%20pas%20cher")
    p.wait_for_selector("#rChips [data-drop]")
    n = p.locator("#rChips [data-drop]").count()
    p.locator("#rChips [data-drop]").first.click()
    p.wait_for_timeout(300)
    assert "sans=" in p.url
    p.reload(wait_until="networkidle")
    p.wait_for_selector("#rResults h2.h-sub")
    assert p.locator("#rChips [data-drop]").count() == n - 1
    share = p.locator("#rShare").get_attribute("data-url") or p.url
    assert not re.search(r"(lat|lon|lng)=", share), share


# ---------------------------------------------------------------- clavier

def test_keyboard_skip_link_and_focus(ctx, server):
    p = open_page(ctx, server, "plats/")
    p.keyboard.press("Tab")
    assert p.evaluate("document.activeElement.className") == "skip"
    p.keyboard.press("Enter")
    assert p.evaluate("document.activeElement.id") == "contenu"
    # le focus reste visible
    p.goto(server + "on-mange-quoi/", wait_until="networkidle")
    for _ in range(4):
        p.keyboard.press("Tab")
    outline = p.evaluate("getComputedStyle(document.activeElement).outlineStyle + getComputedStyle(document.activeElement).boxShadow")
    assert outline and outline != "nonenone", outline


# ---------------------------------------------------------------- contribution

def test_propose_keeps_every_field(ctx, server):
    p = open_page(ctx, server, "proposer/?type=offre&nom=Chez%20Test&id=e2e-nuit")
    p.fill("#propose [name=adresse]", "3 rue de Test, 75011 Paris")
    p.select_option("#propose [name=offre_type]", index=1)
    p.fill("#propose [name=offre]", "Menu iftar — 25 €")
    p.fill("#propose [name=debut]", "2027-02-08")
    p.fill("#propose [name=fin]", "2027-02-01")
    p.fill("#propose [name=lien]", "javascript:alert(1)")
    p.fill("#propose [name=message]", "Ligne 1\nLigne 2")
    p.locator("#propose [type=submit]").click()
    assert "http" in p.locator("#proposeErr").inner_text()
    p.fill("#propose [name=lien]", "https://exemple.fr/menu")
    p.locator("#propose [type=submit]").click()
    assert "fin" in p.locator("#proposeErr").inner_text()
    p.fill("#propose [name=fin]", "2027-03-09")
    p.locator("#propose [type=submit]").click()
    txt = p.locator("#proposeText").input_value()
    for want in ("Chez Test", "e2e-nuit", "3 rue de Test", "Menu iftar — 25 €", "2027-02-08", "2027-03-09", "https://exemple.fr/menu", "Ligne 2", "Restaurateur"):
        assert want in txt, (want, txt)
    p.reload(wait_until="networkidle")
    assert p.locator("#propose [name=message]").input_value() == "Ligne 1\nLigne 2"
    assert p.locator("#propose [name=adresse]").input_value() == "3 rue de Test, 75011 Paris"


# ---------------------------------------------------------------- consentement et services tiers

def test_no_third_party_call_when_services_disabled(ctx, server, pages):
    for path in ("", pages["e2e-nuit"], "recherche/?q=couscous", "reglages/"):
        p = open_page(ctx, server, path)
        p.close()
    ext = [u for u in ctx._external if "tile.openstreetmap.org" not in u]
    assert not ext, ext[:5]


def test_consent_gate(ctx, server):
    ext = lambda: [u for u in ctx._external if "googlesyndication" in u]
    gc = lambda: [u for u in ctx._external if "gc.zgo.at" in u]
    p = open_page(ctx, server, "recette-consentement/")
    assert p.locator("#consent").is_visible()
    assert not ext(), "aucun script publicitaire avant le choix"
    assert gc(), "statistiques sans cookie chargées (configurées, pas de refus)"
    # Refuser = un clic, même poids qu'accepter
    p.locator("#consent [data-consent=no]").click()
    p.reload(wait_until="networkidle")
    assert not p.locator("#consent").count() and not ext()
    # Retrait / changement aussi simple : « Gérer les cookies »
    p.locator("[data-consent-open]").first.click()
    p.locator("#consent [data-consent=yes]").click()
    p.wait_for_timeout(300)
    assert ext(), "publicité chargée après acceptation"
    assert p.locator("aside.ad").first.is_visible()
    n = len(ext())
    p.locator("[data-consent-open]").first.click()
    p.locator("#consent [data-consent=no]").click()
    p.wait_for_load_state("networkidle")
    assert len(ext()) == n, "après retrait, plus aucun chargement publicitaire"
    assert p.evaluate("JSON.parse(localStorage.getItem('tayyib.consent')).ads") is False


def test_do_not_count_me(ctx, server):
    p = open_page(ctx, server, "plats/")
    p.evaluate("localStorage.setItem('tayyib.nocount', 'true')")
    before = len([u for u in ctx._external if "gc.zgo.at" in u])
    p.goto(server + "recette-consentement/", wait_until="networkidle")
    assert len([u for u in ctx._external if "gc.zgo.at" in u]) == before


# ---------------------------------------------------------------- contre-audit (régressions)

def test_wrong_type_storage_on_map(ctx, server):
    """CA-05 : {} au lieu d'une liste ne vide plus la carte ; signalé comme illisible."""
    ctx.add_init_script("try { if (!sessionStorage.getItem('x')) { sessionStorage.setItem('x', '1'); localStorage.setItem('tayyib.favs', '{}'); } } catch (e) {}")
    p = open_page(ctx, server, "carte/?vue=liste")
    p.wait_for_selector("#list .card, #list li", timeout=10000)
    assert "illisible" in p.locator("#storeNotice").inner_text()
    assert not ctx._errors, ctx._errors[:2]


def test_alerts_area_without_place_is_not_saved(ctx, server):
    """CA-06 : « quartier ou ville » sans choix n'enregistre rien et ne couvre pas toute la zone."""
    p = open_page(ctx, server, "nouveautes/")
    p.locator("#alerts [name=on]").check()
    p.wait_for_timeout(300)
    p.select_option("#alerts [name=zone]", "loc")
    p.wait_for_timeout(300)
    s = p.evaluate("JSON.parse(localStorage.getItem('tayyib.alerts') || 'null')")
    assert s is None or s.get("zone") != "loc" or s.get("loc"), s


def test_hostile_url_values(ctx, server):
    """CA-09 / CA-10 : valeurs d'adresse piégées sans effet de bord."""
    p = open_page(ctx, server, 'carte/?tri="&vue=liste')
    assert not ctx._errors, ctx._errors[:2]
    p.wait_for_selector("#list .card, #list li", timeout=10000)
    p = open_page(ctx, server, 'proposer/?type="&nom=Test')
    p.fill("#propose [name=message]", "secret")
    p.fill("#propose [name=adresse]", "1 rue Test, 75011 Paris")
    p.locator("#propose [type=submit]").click()
    p.wait_for_timeout(300)
    # le script tourne malgré la valeur piégée : validation affichée (adresse requise), rien envoyé dans l'adresse
    assert "secret" not in p.url
    assert "secret" in p.locator("#proposeText").input_value()
    p = open_page(ctx, server, "favoris/?ids=constructor,toString,__proto__")
    txt = p.locator("main").inner_text()
    assert "toString" not in txt and "Object" not in txt.split("\n")[0:40].__str__()


# ---------------------------------------------------------------- performance carte V2.2 (non-régression)

def test_map_list_does_not_load_leaflet_until_requested(ctx, server):
    """Sur mobile, une recherche en liste ne télécharge ni Leaflet ni les tuiles."""
    p = ctx.new_page()
    requested = []
    p.on("request", lambda request: requested.append(request.url))
    p.goto(server + "carte/?vue=liste&q=Recette", wait_until="networkidle")
    p.wait_for_selector("#list [data-open]", timeout=10000)
    assert p.locator("#panes").get_attribute("data-view") == "list"
    assert all("Recette" in n for n in p.locator("#list .row-name").all_text_contents())
    assert not any("/vendor/leaflet" in u.lower() or "/vendor/markercluster" in u.lower()
                   or "tile.openstreetmap.org" in u for u in requested), requested
    p.locator("#viewMap").click()
    p.wait_for_selector("#map .leaflet-marker-pane .leaflet-marker-icon", timeout=15000)
    assert p.locator("#panes").get_attribute("data-view") == "map"
    assert any("/vendor/leaflet.js" in u for u in requested)
    assert not ctx._errors, ctx._errors[:3]


def test_map_without_cluster_plugin_keeps_markers(ctx, server):
    """Un plugin indisponible ne doit empêcher ni le fond de carte ni les marqueurs."""
    p = ctx.new_page()
    p.route("**/vendor/leaflet.markercluster.js", lambda route: route.abort())
    p.goto(server + "carte/", wait_until="networkidle")
    p.wait_for_selector("#map .leaflet-marker-pane .pin", timeout=15000)
    assert "leaflet-container" in (p.locator("#map").get_attribute("class") or "")
    assert not ctx._errors, ctx._errors[:3]


def test_map_tiles_and_zoom_remain_usable(ctx, server):
    """V2.2.1 : tuiles visibles, marqueurs présents et zoom opérationnel sans fondu."""
    p = open_page(ctx, server, "carte/")
    p.wait_for_selector("#map .leaflet-tile-loaded", timeout=15000)
    p.wait_for_selector("#map .leaflet-marker-pane .leaflet-marker-icon", timeout=15000)
    assert p.locator("#map .leaflet-tile-loaded").first.evaluate(
        "(tile) => tile.complete && tile.naturalWidth > 0 && getComputedStyle(tile).opacity === '1'"
    )
    p.locator("#map .leaflet-control-zoom-in").click()
    p.wait_for_function(
        "() => [...document.querySelectorAll('#map .leaflet-tile-loaded')].some("
        "tile => tile.src.includes('/13/') && tile.naturalWidth > 0)",
        timeout=15000
    )
    assert not ctx._errors, ctx._errors[:3]


# ---------------------------------------------------------------- identité visuelle V2.3

def test_brand_assets_load_on_home_and_map(ctx, server):
    """Le vrai pictogramme et le lettrage restent lisibles en thème sombre."""
    ctx.add_init_script("try { localStorage.setItem('tayyib.theme', '\"dark\"'); } catch (e) {}")
    for path in ("", "carte/?vue=liste"):
        p = open_page(ctx, server, path)
        for selector in (".brand .logo", ".brand .brand-wordmark"):
            img = p.locator(selector).first
            assert img.is_visible()
            assert img.evaluate("(i) => i.complete && i.naturalWidth > 0"), img.get_attribute("src")
        assert p.locator(".brand .brand-wordmark").first.get_attribute("alt") == "Tayyib"
        assert p.locator(".brand .brand-wordmark").first.evaluate(
            "(i) => getComputedStyle(i).filter !== 'none'"
        )
        p.close()
    assert not ctx._errors, ctx._errors[:3]


# ---------------------------------------------------------------- accessibilité V2.4

def test_map_accessible_controls_and_list(ctx, server):
    """Les groupes ont un nom accessible ; les commandes zoom et la liste sont utilisables au clavier."""
    p = open_page(ctx, server, "carte/")
    p.wait_for_selector("#map .cluster[aria-label]", timeout=15000)
    assert p.locator("#map .cluster[aria-label]").first.get_attribute("aria-label")
    assert p.locator("#q").get_attribute("aria-label")
    for selector in (".leaflet-control-zoom-in", ".leaflet-control-zoom-out"):
        control = p.locator("#map " + selector)
        rect = control.bounding_box()
        assert rect["width"] >= 44 and rect["height"] >= 44, rect
        assert control.get_attribute("aria-label") or control.get_attribute("title")
    p.locator("#viewList").focus()
    p.keyboard.press("Enter")
    assert p.locator("#viewList").get_attribute("aria-pressed") == "true"
    p.wait_for_selector("#list [data-open]", timeout=10000)
    row = p.locator("#list [data-open]").first
    row.focus()
    p.keyboard.press("Enter")
    assert p.locator("#detail").is_visible()
    assert not ctx._errors, ctx._errors[:3]


def test_compare_scroll_inside_panel_at_320(ctx, server):
    """Le tableau reste défilable sans imposer de défilement horizontal à la page."""
    p = ctx.new_page()
    p.set_viewport_size({"width": 320, "height": 640})
    p.goto(server + "comparer/?ids=e2e-nuit,e2e-xss", wait_until="networkidle")
    panel = p.locator(".cmp-wrap")
    panel.wait_for(state="visible", timeout=10000)
    assert panel.get_attribute("tabindex") == "0"
    assert panel.evaluate("(e) => e.scrollWidth > e.clientWidth")
    assert p.locator("#cmpKeep").is_visible()
    assert p.locator("#cmpKeep").evaluate("(e) => e.getBoundingClientRect().right <= innerWidth + 1")
    def check_reflow():
        result = p.evaluate("""() => ({
            viewport: innerWidth, actual: document.documentElement.scrollWidth,
            offenders: [...document.querySelectorAll('body *')].filter(e => {
              const r = e.getBoundingClientRect();
              return r.width > 0 && r.right > innerWidth + 1
                && !e.closest('.cmp-wrap, .sr, .sr-only, .skip');
            }).slice(0,12).map(e => ({tag: e.tagName, id:e.id, className:String(e.className), right:e.getBoundingClientRect().right}))
        })""")
        assert result["actual"] <= result["viewport"] + 1, result
    check_reflow()
    panel.evaluate("(e) => e.scrollLeft = e.scrollWidth")
    assert panel.evaluate("(e) => e.scrollLeft > 0")
    check_reflow()
    assert not ctx._errors, ctx._errors[:3]


def test_invalid_or_expired_ad_consent_requires_new_choice(ctx, server):
    """Le prototype isolé ne doit pas interpréter une valeur ancienne ou invalide comme un accord."""
    p = open_page(ctx, server, "recette-consentement/")
    for date in ("2020-01-01", "2099-01-01", "2026-02-30", "<img src=x onerror=alert(1)>"):
        p.evaluate("(d) => localStorage.setItem('tayyib.consent', JSON.stringify({v:1, ads:true, date:d}))", date)
        p.reload(wait_until="networkidle")
        assert p.locator("#consent").is_visible(), date
        assert p.evaluate("window.TayyibConsent.choice()") is None
        assert not [u for u in ctx._external if "googlesyndication" in u], date
    assert not ctx._errors, ctx._errors[:3]


def test_census_date_is_separate_from_certificate(ctx, server, pages):
    p = open_page(ctx, server, pages["e2e-nuit"])
    passport = p.locator("#passeport")
    passport.locator("summary").click()
    assert passport.locator('time[datetime="2026-12-10"]').is_visible()
    assert "Information halal recensée le" in passport.inner_text()
    assert "aucun certificat consulté" in passport.inner_text()
    assert passport.locator('a[href="https://example.org/recette"]').is_visible()
    assert "Certification vérifiée" not in passport.inner_text()
    assert not ctx._errors, ctx._errors[:3]


# ---------------------------------------------------------------- démarrage parallèle V2.8

def test_map_single_data_request_and_lazy_mobile_list(ctx, server):
    """Le démarrage anticipé ne double ni les données ni Leaflet ; liste recréée sans recharger."""
    p = ctx.new_page()
    requested = []
    p.on("request", lambda r: requested.append(r.url))
    p.goto(server + "carte/", wait_until="networkidle")
    p.wait_for_selector("#map .leaflet-marker-pane .leaflet-marker-icon", timeout=15000)
    assert p.locator("#list [data-open]").count() == 0
    count = p.locator("#mapCount").inner_text()
    p.locator("#viewList").click()
    p.wait_for_selector("#list [data-open]", timeout=10000)
    assert p.locator("#count").inner_text() == count
    p.locator("#viewMap").click()
    assert p.locator("#list [data-open]").count() == 0
    p.set_viewport_size({"width": 1200, "height": 800})
    p.wait_for_selector("#list [data-open]", timeout=10000)
    assert len([u for u in requested if u.endswith("/data/restaurants.json")]) == 1, requested
    assert len([u for u in requested if u.endswith("/vendor/leaflet.js")]) == 1, requested
    assert not ctx._errors, ctx._errors[:3]


def test_map_core_failure_restores_list(ctx, server):
    p = ctx.new_page()
    p.route("**/vendor/leaflet.js", lambda route: route.abort())
    p.goto(server + "carte/", wait_until="networkidle")
    p.wait_for_selector("#list [data-open]", timeout=15000)
    assert p.locator("#viewList").get_attribute("aria-pressed") == "true"
    assert not ctx._errors, ctx._errors[:3]


def test_web_home_transparency_and_categories(ctx, server):
    p = open_page(ctx, server, "")
    assert p.locator(".quality-panel").count() == 0
    assert p.locator(".category-grid a").count() > 0
    assert "adresses" in p.locator(".category-grid").inner_text()
    assert p.locator(".budget-pills a").count() > 0
    assert p.locator("#h-documented").is_visible()
    assert p.locator("#h-cheap").inner_text() == "Prix relevés"
    assert not p.locator('a[href*="/releases/download/android/"]').count()
    assert not ctx._errors, ctx._errors[:3]


def test_quick_budget_and_suggestions(ctx, server):
    p = open_page(ctx, server, "")
    p.locator("#h-q").fill("Rec")
    p.wait_for_selector("#h-sg [role=option]", timeout=10000)
    assert p.locator("#h-sg [role=option]").count() > 0
    p.locator("#h-q").press("Escape")
    p.locator(".budget-pills a").first.click()
    p.wait_for_selector("#budgetResult .rcard", timeout=10000)
    assert not p.locator("#budgetFilters").evaluate("(e) => e.open")
    assert not p.locator("#budget [name=guests]").is_visible()
    assert not ctx._errors, ctx._errors[:3]
