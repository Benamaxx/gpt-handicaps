import undetected_chromedriver as uc
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
import pandas as pd
import os
import time
import ssl
import tkinter as tk
from tkinter import messagebox, scrolledtext
import threading
import sys

# Configuration SSL
os.environ["WDM_SSL_VERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context

BASE_URL = "https://oddspedia.com/fr"


# ---------------------------
# SELENIUM / DRIVER
# ---------------------------
def setup_driver():
    try:
        options = uc.ChromeOptions()
        bot_profile = os.path.join(os.getcwd(), "oddpedia-profile")
        options.add_argument(f"--user-data-dir={bot_profile}")
        options.add_argument("--disable-backgrounding-occluded-windows")
        options.page_load_strategy = "eager"

        # ✅ Chrome 144
        driver = uc.Chrome(options=options, version_main=144)

        driver.execute_cdp_cmd(
            "Network.setBlockedURLs",
            {
                "urls": [
                    "*clarity.ms*",
                    "*bing.com*",
                    "*doubleclick.net*",
                    "*google-analytics.com*",
                    "*.png",
                    "*.jpg",
                    "*.jpeg",
                ]
            },
        )
        return driver
    except Exception as e:
        print("ERREUR setup_driver:", e)
        raise


def draw_red_dot(driver, x, y):
    try:
        driver.execute_script(
            f"""
            var dot = document.createElement('div');
            dot.style.height = '10px';
            dot.style.width = '10px';
            dot.style.backgroundColor = 'red';
            dot.style.position = 'absolute';
            dot.style.left = '{x}px';
            dot.style.top = '{y}px';
            dot.style.zIndex = '10000';
            dot.style.borderRadius = '50%';
            dot.style.border = '2px solid yellow';
            dot.style.pointerEvents = 'none';
            document.body.appendChild(dot);
        """
        )
    except Exception:
        pass


def accept_cookie(driver):
    try:
        accept_cookie_button = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button.cookie-btn.cookie-btn__primary"))
        )
        accept_cookie_button.click()
    except TimeoutException:
        pass


def bypass_cloud_flare_bot_detection(driver, actions_chains=None):
    if actions_chains is None:
        actions_chains = ActionChains(driver)

    if "Un instant" not in driver.title and "Just a moment" not in driver.title:
        return

    print("Bot_Detection_Found - Attempting Bypass")
    while "Un instant" in driver.title or "Just a moment" in driver.title:
        try:
            driver.maximize_window()
            try:
                element = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, "p")))
                time.sleep(2)
                print(element.text)
                rect = element.rect
                offset_x = -433
                offset_y = 77
            except Exception:
                element = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "p.spacer-bottom"))
                )
                time.sleep(2)
                print(element.text)
                rect = element.rect
                offset_x = -433
                offset_y = 126

            target_x = rect["x"] + (rect["width"] / 2) + offset_x
            target_y = rect["y"] + (rect["height"] / 2) + offset_y

            draw_red_dot(driver, target_x, target_y)
            actions_chains.move_to_element(element).move_by_offset(offset_x, offset_y).click().perform()
            time.sleep(5)
        except Exception as e:
            print(f"Erreur Bypass CF: {e}")
            pass


def safe_click(driver, element):
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        WebDriverWait(driver, 2).until(lambda d: element.is_displayed() and element.is_enabled())
        element.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", element)
        except Exception:
            pass


def close_modal_safe(driver):
    try:
        close_btns = driver.find_elements(By.CSS_SELECTOR, "button.old-modal__close, button.modal__close")
        for btn in close_btns:
            if btn.is_displayed():
                driver.execute_script("arguments[0].click();", btn)
                time.sleep(0.5)
    except Exception:
        pass


# ---------------------------
# LOGIN (MIS À JOUR)
# ---------------------------
def login(driver, email, password):
    if not email or not password:
        print("Email ou mot de passe vide -> login ignoré.")
        return

    wait = WebDriverWait(driver, 20)

    try:
        wait.until(EC.presence_of_element_located((By.ID, "header-desktop")))
        time.sleep(0.5)

        login_btn = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#header-desktop .user-dropdown button"))
        )
        driver.execute_script("arguments[0].click();", login_btn)
        print("Bouton Login cliqué.")

        wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, "div.old-modal__body, div.modal[role='dialog'], div[role='dialog']")
            )
        )
        time.sleep(0.3)

        email_input = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "input[name='email'], input[type='email'], input[autocomplete='email']")
            )
        )
        pass_input = wait.until(
            EC.presence_of_element_located(
                (
                    By.CSS_SELECTOR,
                    "input[name='password'], input[type='password'], input[autocomplete='current-password']",
                )
            )
        )

        email_input.click()
        email_input.send_keys(Keys.CONTROL + "a", Keys.DELETE)
        email_input.send_keys(email)

        pass_input.click()
        pass_input.send_keys(Keys.CONTROL + "a", Keys.DELETE)
        pass_input.send_keys(password)

        time.sleep(0.2)
        pass_input.send_keys(Keys.RETURN)

        time.sleep(1)

        for b in driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], button.btn, button.btn-primary"):
            t = (b.text or "").strip().lower()
            if any(k in t for k in ["login", "se connecter", "connexion", "sign in"]):
                if b.is_displayed() and b.is_enabled():
                    driver.execute_script("arguments[0].click();", b)
                    print("Bouton submit cliqué.")
                    break

        try:
            wait.until_not(
                EC.visibility_of_element_located(
                    (By.CSS_SELECTOR, "div.old-modal__body, div.modal[role='dialog'], div[role='dialog']")
                )
            )
            print("Connecté (modale fermée).")
        except TimeoutException:
            print("Login tenté, modale toujours visible (captcha / identifiants / UI).")

    except Exception as e:
        print("Erreur Login:", repr(e))


# ---------------------------
# EXTRACTION
# ---------------------------
def extract_data(driver, equipes, scores):
    cotes = {
        "DOM": equipes[0],
        "EXT": equipes[1],
        "Score_DOM": scores[0],
        "Score_EXT": scores[1],
        "Score_HT_DOM": "0",
        "Score_HT_EXT": "0",
    }

    markets = [
        "1X2",
        "1X2_HT",
        "Chance_Double",
        "Buts_Total_1.5",
        "Buts_Total_2.5",
        "Buts_Total_3.5",
        "Buts_Total_1.5_HT",
        "Buts_Total_2.5_HT",
        "Buts_Total_3.5_HT",
    ]
    asian_handicaps = [
        "-2.5/+2.5",
        "-1.5/+1.5",
        "-1/+1",
        "-0.5/+0.5",
        "0",
        "+0.5/-0.5",
        "+1/-1",
        "+1.5/-1.5",
        "+2.5/-2.5",
    ]

    for m in markets:
        cotes[f"{m}_close"] = {}
        cotes[f"{m}_open"] = {}
    for ah in asian_handicaps:
        cotes[f"Asian_Handicap_{ah}_close"] = {}
        cotes[f"Asian_Handicap_{ah}_open"] = {}
        cotes[f"Asian_Handicap_{ah}_HT_close"] = {}
        cotes[f"Asian_Handicap_{ah}_HT_open"] = {}

    try:
        wait = WebDriverWait(driver, 5)

        # 1. Header match
        try:
            match_header = wait.until(EC.presence_of_element_located((By.ID, "matchup-header")))
            cotes["Championat"] = match_header.find_element(By.CSS_SELECTOR, "span.matchup-header-league__name").text
            cotes["date"] = (
                match_header.find_element(By.CSS_SELECTOR, "div.matchup-header-postmatch-info")
                .text.split("\n")[-1]
            )

            ht_text = match_header.find_element(By.CSS_SELECTOR, "div.matchup-header-postmatch-info").text
            if "HT" in ht_text:
                ht_scores = (
                    ht_text.split("\n")[-2]
                    .replace("(", "")
                    .replace(")", "")
                    .replace("HT", "")
                    .replace(" ", "")
                    .split("-")
                )
                if len(ht_scores) == 2:
                    cotes["Score_HT_DOM"], cotes["Score_HT_EXT"] = ht_scores[0], ht_scores[1]

        except TimeoutException:
            print("Header du match introuvable (Erreur chargement)")
            return None
        except Exception as e:
            print(f"Info header manquante: {e}")

        # 2. Aller onglet Cotes
        try:
            nav_items = match_header.find_elements(By.CSS_SELECTOR, "li.page-nav-item")
            for item in nav_items:
                if "Côtes" in item.text:
                    if "active" not in item.get_attribute("class"):
                        safe_click(driver, item)
        except Exception:
            pass

        # 3. Comparez + modal
        try:
            time.sleep(2)
            compare_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[.//span[normalize-space()='Comparez']]"))
            )
            compare_btn.click()

            modal = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div.modal[role='dialog']")))
            dropdown_market = wait.until(EC.element_to_be_clickable((By.ID, "matchup-odds-comparison-nav-market-dd")))
        except TimeoutException:
            print("Bouton 'Comparez' introuvable -> Match ignoré.")
            return "SKIP"
        except Exception as e:
            print(f"Erreur ouverture modale: {e}")
            return None

        # =====================================================
        # FIX HANDICAPS : Helpers + Sélection + Guards + Parsing
        # =====================================================
        def _norm(s: str) -> str:
            return (s or "").replace(",", ".").replace(" ", "").strip()

        def _current_handicap_text() -> str:
            try:
                dd = driver.find_element(By.ID, "matchup-odds-comparison-nav-handicap-dd")
                return _norm(dd.text)
            except Exception:
                return ""

        def _expected_handicap_from_market_key(market_key: str):
            parts = market_key.split("_")
            if market_key.startswith("Asian_Handicap_") and len(parts) >= 3:
                return _norm(parts[2])
            if market_key.startswith("Buts_Total_") and len(parts) >= 3:
                return _norm(parts[2])
            return None

        def _guard_handicap_matches_market(market_key: str) -> bool:
            expected = _expected_handicap_from_market_key(market_key)
            if expected is None:
                return True
            current = _current_handicap_text()
            if current != expected:
                print(f"[GUARD] mismatch handicap: attendu='{expected}' dropdown='{current}' market={market_key}")
                return False
            return True

        def _parse_row_odds_text(row_text: str, n: int):
            lines = [x.strip() for x in (row_text or "").split("\n") if x.strip()]
            lines = [x for x in lines if x.lower() != "pinnacle"]
            if len(lines) < n:
                return None
            return lines[-n:]

        def get_pinnacle_odds(modal_element, market_key, subcats):
            try:
                if not _guard_handicap_matches_market(market_key):
                    return

                row = modal_element.find_element(
                    By.XPATH,
                    ".//div[contains(@class,'matchup-odds-comparison-table__row')][.//img[@alt='Pinnacle']]",
                )

                odds_only = _parse_row_odds_text(row.text, len(subcats))
                if not odds_only:
                    return

                for idx, cat in enumerate(subcats):
                    cotes[f"{market_key}_close"][cat] = odds_only[idx]

                hist_btn = row.find_element(By.CSS_SELECTOR, "button.matchup-odds-comparison-table__row-movement-button")
                driver.execute_script("arguments[0].click();", hist_btn)
                time.sleep(0.4)

                open_boxes = WebDriverWait(driver, 5).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.matchup-odd-movement__odd-box--opening"))
                )
                if len(open_boxes) >= len(subcats):
                    for idx, cat in enumerate(subcats):
                        cotes[f"{market_key}_open"][cat] = open_boxes[idx].text

                try:
                    close_hist = driver.find_element(
                        By.CSS_SELECTOR, "div.old-modal__container-inner button.old-modal__close"
                    )
                    driver.execute_script("arguments[0].click();", close_hist)
                except Exception:
                    pass
            except Exception:
                try:
                    driver.find_element(
                        By.CSS_SELECTOR, "div.old-modal__container-inner button.old-modal__close"
                    ).click()
                except Exception:
                    pass

        def select_market(market_name):
            try:
                dropdown_market.click()
                opt = wait.until(
                    EC.element_to_be_clickable(
                        (By.XPATH, f"//div[@class='dropdown-menu-item'][normalize-space()='{market_name}']")
                    )
                )
                opt.click()
                time.sleep(0.2)
                return True
            except Exception:
                try:
                    dropdown_market.click()
                except Exception:
                    pass
                return False

        def select_handicap_value(val: str) -> bool:
            try:
                val_norm = _norm(val)

                dd = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.ID, "matchup-odds-comparison-nav-handicap-dd"))
                )

                driver.execute_script("arguments[0].click();", dd)
                time.sleep(0.15)

                opts = WebDriverWait(driver, 5).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.dropdown-menu-item"))
                )

                target = None
                for opt in opts:
                    if _norm(opt.text) == val_norm:
                        target = opt
                        break

                if target is None:
                    try:
                        driver.execute_script("arguments[0].click();", dd)
                    except Exception:
                        pass
                    print(f"[WARN] Handicap '{val}' absent -> SKIP")
                    return False

                driver.execute_script("arguments[0].click();", target)
                WebDriverWait(driver, 5).until(lambda d: _current_handicap_text() == val_norm)
                time.sleep(0.15)
                return True

            except Exception as e:
                print(f"[WARN] handicap {val} non sélectionnable: {e}")
                try:
                    driver.find_element(By.ID, "matchup-odds-comparison-nav-handicap-dd").click()
                except Exception:
                    pass
                return False

        def get_pinnacle_odds_ht(modal_element, market_key, subcats):
            try:
                buttons = modal_element.find_elements(By.CSS_SELECTOR, "div.btn-group-item")
                ht_btn = None
                for b in buttons:
                    if b.text.strip() == "1ère mi-temps":
                        ht_btn = b
                        break
                if ht_btn is None:
                    return

                driver.execute_script("arguments[0].click();", ht_btn)
                time.sleep(0.6)

                base_key = market_key.replace("_HT", "")
                if not _guard_handicap_matches_market(base_key):
                    return

                row = modal_element.find_element(
                    By.XPATH,
                    ".//div[contains(@class,'matchup-odds-comparison-table__row')][.//img[@alt='Pinnacle']]",
                )

                odds_only = _parse_row_odds_text(row.text, len(subcats))
                if not odds_only:
                    return

                for idx, cat in enumerate(subcats):
                    cotes[f"{market_key}_close"][cat] = odds_only[idx]

                hist_btn = row.find_element(By.CSS_SELECTOR, "button.matchup-odds-comparison-table__row-movement-button")
                driver.execute_script("arguments[0].click();", hist_btn)
                time.sleep(0.4)

                open_boxes = WebDriverWait(driver, 5).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.matchup-odd-movement__odd-box--opening"))
                )
                if len(open_boxes) >= len(subcats):
                    for idx, cat in enumerate(subcats):
                        cotes[f"{market_key}_open"][cat] = open_boxes[idx].text

                try:
                    close_hist = driver.find_element(
                        By.CSS_SELECTOR, "div.old-modal__container-inner button.old-modal__close"
                    )
                    driver.execute_script("arguments[0].click();", close_hist)
                except Exception:
                    pass

            except Exception:
                try:
                    driver.find_element(
                        By.CSS_SELECTOR, "div.old-modal__container-inner button.old-modal__close"
                    ).click()
                except Exception:
                    pass
            finally:
                try:
                    buttons_reset = modal_element.find_elements(By.CSS_SELECTOR, "div.btn-group-item")
                    for br in buttons_reset:
                        if br.text.strip() == "Résultat du match":
                            driver.execute_script("arguments[0].click();", br)
                            time.sleep(0.4)
                            break
                except Exception:
                    pass

        # -------- extraction --------
        get_pinnacle_odds(modal, "1X2", ["DOM", "NUL", "EXT"])
        if not cotes["1X2_open"].get("DOM"):
            print("Cotes d'ouverture 1X2 manquantes chez Pinnacle -> SKIP du match.")
            try:
                close_btn = driver.find_element(By.CSS_SELECTOR, "button.modal__close")
                driver.execute_script("arguments[0].click();", close_btn)
            except Exception:
                pass
            return "SKIP"

        time.sleep(0.3)
        get_pinnacle_odds_ht(modal, "1X2_HT", ["DOM", "NUL", "EXT"])

        # Buts Total
        if select_market("Buts Total"):
            for val in ["1.5", "2.5", "3.5"]:
                if not select_handicap_value(val):
                    continue
                time.sleep(0.3)
                get_pinnacle_odds(modal, f"Buts_Total_{val}", ["PLUS", "MOINS"])
                time.sleep(0.3)
                get_pinnacle_odds_ht(modal, f"Buts_Total_{val}_HT", ["PLUS", "MOINS"])

        # Asian Handicap (IMPORTANT : HT seulement si sélection OK)
        time.sleep(0.3)
        if select_market("Asian Handicap"):
            for val in asian_handicaps:
                key_name = f"Asian_Handicap_{val}"

                if not select_handicap_value(val):
                    continue

                time.sleep(0.3)
                get_pinnacle_odds(modal, key_name, ["DOM", "EXT"])
                time.sleep(0.3)
                get_pinnacle_odds_ht(modal, f"{key_name}_HT", ["DOM", "EXT"])

        close_modal_safe(driver)

    except Exception as e:
        print(f"Erreur globale extract_data: {e}")
        close_modal_safe(driver)
        return None

    print(cotes)
    return cotes


# ---------------------------
# NAVIGATION SAISON / URL
# ---------------------------
def go_to_start_of_season(driver, match_odds_container, year="25/26"):
    print("Navigation vers le début de la liste...")
    date_change_container = driver.find_element(
        By.CSS_SELECTOR, "div.content__header.content__header--league.d-flex.bg-secondary"
    )
    button_date = date_change_container.find_element(By.CSS_SELECTOR, "button.old-dropdown__toggle")
    button_date.click()
    elements_de_list = date_change_container.find_elements(By.CSS_SELECTOR, "div.old-dropdown__list-item")
    for element in elements_de_list:
        if element.text.strip() == year:
            element.click()
    time.sleep(2)

    while True:
        try:
            container = driver.find_element(By.ID, "match-odds")
            prev_btn = container.find_element(By.CSS_SELECTOR, "button.ml-pagination__btn.ml-pagination__btn--prev")
            if "disabled" in prev_btn.get_attribute("class"):
                break
            driver.execute_script("arguments[0].click();", prev_btn)
            time.sleep(0.3)
        except Exception:
            break


def treat_url(url, driver, year_season):
    clean_url = url.strip()
    print(f"\n{'='*80}\nTraitement: {clean_url}\n{'='*80}")

    file_name = f'{"_".join(clean_url.split("/")[-3:])}.xlsx'
    existing_keys = set()

    if os.path.exists(file_name):
        try:
            prev_df = pd.read_excel(file_name, index_col=0)
            for _, row in prev_df.iterrows():
                key = (
                    f"{str(row.get('DOM','')).strip()}_"
                    f"{str(row.get('EXT','')).strip()}_"
                    f"{str(row.get('Score_DOM','')).strip()}_"
                    f"{str(row.get('Score_EXT','')).strip()}"
                )
                existing_keys.add(key)
            print(f"-> {len(existing_keys)} matchs déjà en base.")
        except Exception as e:
            print(f"Erreur lecture Excel existant: {e}")

    try:
        driver.get(clean_url)
        bypass_cloud_flare_bot_detection(driver)
        wait = WebDriverWait(driver, 10)
        match_odds_container = wait.until(EC.presence_of_element_located((By.ID, "match-odds")))

        go_to_start_of_season(driver, match_odds_container, year_season)

        while True:
            try:
                match_odds_container = driver.find_element(By.ID, "match-odds")
                parts = match_odds_container.text.split("\n")
                current_week = parts[1] if len(parts) > 1 else "Unknown"
            except Exception:
                current_week = "Unknown"

            print(f"Traitement semaine: {current_week}")

            match_elements = match_odds_container.find_elements(By.CSS_SELECTOR, "div.game-list-item.relative.bg-white")

            page_new_data = []
            i = 0

            while i < len(match_elements):
                try:
                    match_odds_container = driver.find_element(By.ID, "match-odds")
                    match_elements = match_odds_container.find_elements(
                        By.CSS_SELECTOR, "div.game-list-item.relative.bg-white"
                    )

                    if i >= len(match_elements):
                        break

                    e = match_elements[i]

                    team_names = e.find_element(By.CSS_SELECTOR, "div.team-names-stack").text.split("\n")
                    try:
                        score_container = e.find_element(By.CSS_SELECTOR, "div.game-score").text.split("\n")
                    except Exception:
                        score_container = []

                    if len(team_names) >= 2 and len(score_container) >= 2 and "AUCUNE COTE" not in e.text:
                        dom, ext = team_names[0].strip(), team_names[1].strip()
                        s_dom, s_ext = score_container[0].strip(), score_container[1].strip()
                        current_key = f"{dom}_{ext}_{s_dom}_{s_ext}"

                        if current_key in existing_keys:
                            print(f"Ignoré (Doublon): {current_key}")
                            i += 1
                            continue

                        print(f"Scraping: {current_key}")

                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", e)
                        time.sleep(0.5)
                        e.click()

                        data = extract_data(driver, [dom, ext], [s_dom, s_ext])

                        if data == "SKIP":
                            print(f"Match {current_key} ignoré (Pas de cotes).")
                            close_modal_safe(driver)
                            i += 1
                            continue

                        if data is None:
                            print(f"!!! ERREUR CHARGEMENT DÉTECTÉE SUR {current_key} !!!")
                            print("Tentative de récupération : Refresh et retour à la semaine...")

                            driver.refresh()
                            time.sleep(3)
                            bypass_cloud_flare_bot_detection(driver)
                            accept_cookie(driver)

                            wait.until(EC.presence_of_element_located((By.ID, "match-odds")))
                            go_to_start_of_season(driver, None, year_season)

                            print(f"Recherche de la semaine : {current_week}")
                            while True:
                                try:
                                    container = driver.find_element(By.ID, "match-odds")
                                    parts2 = container.text.split("\n")
                                    week_txt = parts2[1] if len(parts2) > 1 else ""

                                    if week_txt == current_week:
                                        print("Semaine retrouvée. Reprise du scraping.")
                                        break

                                    next_btn = container.find_element(
                                        By.CSS_SELECTOR, "button.ml-pagination__btn.ml-pagination__btn--next"
                                    )
                                    if "disabled" in next_btn.get_attribute("class"):
                                        print("Impossible de retrouver la semaine (Fin de liste atteinte).")
                                        break

                                    driver.execute_script("arguments[0].click();", next_btn)
                                    WebDriverWait(driver, 5).until(
                                        lambda d: d.find_element(By.ID, "match-odds").text.split("\n")[1] != week_txt
                                    )
                                except Exception as nav_err:
                                    print(f"Erreur navigation recovery: {nav_err}")
                                    break

                            continue

                        if data.get("1X2_close", {}).get("DOM", "-") != "-":
                            page_new_data.append(data)
                            existing_keys.add(current_key)
                        else:
                            print("Données vides, ignoré.")

                    i += 1

                except StaleElementReferenceException:
                    continue
                except Exception as ex:
                    print(f"Erreur match item: {ex}")
                    i += 1
                    continue

            if page_new_data:
                df_new = pd.json_normalize(page_new_data, sep="_")
                if os.path.exists(file_name):
                    df_old = pd.read_excel(file_name, index_col=0)
                    df_final = pd.concat([df_old, df_new], ignore_index=True)
                else:
                    df_final = df_new

                df_final.to_excel(file_name)
                print(f"Sauvegarde effectuée ({len(page_new_data)} nouveaux matchs).")

            try:
                match_odds_container = driver.find_element(By.ID, "match-odds")
                next_btn = match_odds_container.find_element(
                    By.CSS_SELECTOR, "button.ml-pagination__btn.ml-pagination__btn--next"
                )
                if "disabled" in next_btn.get_attribute("class"):
                    print("Fin de la liste atteinte.")
                    break

                driver.execute_script("arguments[0].click();", next_btn)

                WebDriverWait(driver, 10).until(
                    lambda d: d.find_element(By.ID, "match-odds").text.split("\n")[1] != current_week
                )
            except Exception as e:
                print(f"Erreur pagination ou fin de liste: {e}")
                break

    except Exception as e:
        print(f"Erreur critique sur l'URL {clean_url}: {e}")


# ---------------------------
# GUI
# ---------------------------
class ScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Oddspedia Scraper")
        self.root.geometry("600x500")

        self.driver = None

        self.lbl_url = tk.Label(root, text="Entrez l'URL du championnat :")
        self.lbl_url.pack(pady=5)

        self.entry_url = tk.Entry(root, width=70)
        self.entry_url.pack(pady=5)

        self.lbl_year = tk.Label(root, text="Saison (ex: 25/26) :")
        self.lbl_year.pack(pady=2)

        self.entry_year = tk.Entry(root, width=20)
        self.entry_year.insert(0, "25/26")
        self.entry_year.pack(pady=5)

        self.btn_add = tk.Button(root, text="Ajouter à la liste", command=self.add_url)
        self.btn_add.pack(pady=5)

        self.listbox_urls = tk.Listbox(root, width=70, height=8)
        self.listbox_urls.pack(pady=5)

        self.btn_del = tk.Button(root, text="Supprimer sélection", command=self.delete_url)
        self.btn_del.pack(pady=2)

        frame_auth = tk.Frame(root)
        frame_auth.pack(pady=10)

        tk.Label(frame_auth, text="Email :").grid(row=0, column=0, padx=5)
        self.entry_email = tk.Entry(frame_auth, width=25)
        self.entry_email.insert(0, "")
        self.entry_email.grid(row=0, column=1, padx=5)

        tk.Label(frame_auth, text="Mdp :").grid(row=0, column=2, padx=5)
        self.entry_pass = tk.Entry(frame_auth, width=20, show="*")
        self.entry_pass.insert(0, "")
        self.entry_pass.grid(row=0, column=3, padx=5)

        self.btn_start = tk.Button(
            root,
            text="LANCER L'EXTRACTION",
            bg="green",
            fg="white",
            font=("Arial", 12, "bold"),
            command=self.start_thread,
        )
        self.btn_start.pack(pady=15)

        self.lbl_log = tk.Label(root, text="Logs :")
        self.lbl_log.pack()
        self.log_area = scrolledtext.ScrolledText(root, width=80, height=12, state="disabled")
        self.log_area.pack(pady=5)

        sys.stdout = self
        sys.stderr = self

    def write(self, text):
        self.log_area.config(state="normal")
        self.log_area.insert(tk.END, text)
        self.log_area.see(tk.END)
        self.log_area.config(state="disabled")

    def flush(self):
        pass

    def add_url(self):
        url = self.entry_url.get().strip()
        if url:
            self.listbox_urls.insert(tk.END, url)
            self.entry_url.delete(0, tk.END)

    def delete_url(self):
        sel = self.listbox_urls.curselection()
        if sel:
            self.listbox_urls.delete(sel)

    def start_thread(self):
        urls = self.listbox_urls.get(0, tk.END)
        if not urls:
            messagebox.showwarning("Attention", "La liste des URLs est vide.")
            return

        self.btn_start.config(state=tk.DISABLED, text="En cours...")

        t = threading.Thread(target=self.run_scraping, args=(urls,))
        t.start()

    def run_scraping(self, urls):
        try:
            print("Démarrage du processus...")

            if self.driver is None:
                print("Initialisation du navigateur...")
                self.driver = setup_driver()

            user_email = self.entry_email.get().strip()
            user_pass = self.entry_pass.get().strip()
            target_year = self.entry_year.get().strip()
            print(f"Saison ciblée : {target_year}")

            try:
                self.driver.get(BASE_URL)
                bypass_cloud_flare_bot_detection(self.driver, ActionChains(self.driver))
                accept_cookie(self.driver)
                login(self.driver, user_email, user_pass)
            except Exception as e:
                print(f"Erreur lors de l'initialisation : {e}")

            for url in urls:
                try:
                    treat_url(url, self.driver, target_year)
                except Exception as e:
                    print(f"Erreur sur l'URL {url}: {e}")

            print("\n--- TOUTES LES TÂCHES SONT TERMINÉES ---")
            messagebox.showinfo("Terminé", "Extraction terminée pour toutes les URLs.")

        except Exception as e:
            print("ERREUR FATALE run_scraping:", repr(e))

        finally:
            self.btn_start.config(state=tk.NORMAL, text="LANCER L'EXTRACTION")


# ---------------------------
# MAIN
# ---------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ScraperGUI(root)

    def on_closing():
        if messagebox.askokcancel("Quitter", "Voulez-vous fermer le scraper ?"):
            try:
                if app.driver is not None:
                    app.driver.quit()
            except Exception:
                pass
            root.destroy()
            sys.exit()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()
