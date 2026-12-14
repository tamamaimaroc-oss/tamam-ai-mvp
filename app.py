import os
import json
import time
from datetime import datetime
import requests
import streamlit as st
from dotenv import load_dotenv
from fpdf import FPDF
from supabase import create_client, Client
from num2words import num2words

load_dotenv()

st.set_page_config(page_title="TAMAM AI - Facturation & Devis", page_icon="📄", layout="centered")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
supabase: Client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

if "session" in st.session_state and st.session_state["session"] is not None:
    try:
        supabase.auth.set_session(
            st.session_state["session"].access_token,
            st.session_state["session"].refresh_token
        )
    except Exception:
        pass

def appeler_gemini_direct(prompt_texte):
    modeles = ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"]
    derniere_erreur = ""
    hote = "generativelanguage." + "googleapis.com"
    chemin = "/v1beta/models/"
    for modele in modeles:
        url = f"https://{hote}{chemin}{modele}:generateContent?key={GEMINI_API_KEY}"
        payload = {"contents": [{"parts": [{"text": prompt_texte}]}]}
        try:
            r = requests.post(url, json=payload, timeout=25)
            if r.status_code == 200:
                data = r.json()
                return data["candidates"][0]["content"]["parts"][0]["text"], None
            else:
                derniere_erreur = f"HTTP {r.status_code} ({modele}): {r.text}"
        except Exception as e:
            derniere_erreur = str(e)
        time.sleep(1)
    return None, derniere_erreur

def montant_en_lettres(montant):
    entier = int(montant)
    centimes = round((montant - entier) * 100)
    texte = num2words(entier, lang="fr").capitalize() + " dirhams"
    if centimes > 0:
        texte += f" et {num2words(centimes, lang='fr')} centimes"
    return texte

def creer_pdf(profil, doc_data, numero_doc):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=20)
    
    chemin_arial = r"C:\Windows\Fonts\arial.ttf"
    if os.path.exists(chemin_arial):
        pdf.add_font("ArialUnicode", "", chemin_arial)
        pdf.add_font("ArialUnicode", "B", r"C:\Windows\Fonts\arialbd.ttf")
        pdf.add_font("ArialUnicode", "I", r"C:\Windows\Fonts\ariali.ttf")
        police = "ArialUnicode"
    else:
        police = "Helvetica"

    # Bandeau supérieur bleu nuit professionnel
    pdf.set_fill_color(24, 54, 97)
    pdf.rect(0, 0, 210, 14, style="F")
    pdf.ln(10)

    # Titre du document et Date à droite
    date_jour = datetime.now().strftime("%d/%m/%Y")
    pdf.set_font(police, "B", 20)
    pdf.set_text_color(24, 54, 97)
    pdf.cell(110, 10, f"{doc_data['type_doc'].upper()}")
    pdf.set_font(police, "B", 11)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(80, 10, f"N° {numero_doc}  |  Date : {date_jour}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # Deux blocs côte à côte : Émetteur (Gauche) & Client (Droite)
    y_debut_blocs = pdf.get_y()
    
    # Bloc Émetteur
    pdf.set_fill_color(245, 247, 250)
    pdf.rect(10, y_debut_blocs, 90, 32, style="F")
    pdf.set_xy(13, y_debut_blocs + 3)
    pdf.set_font(police, "B", 10)
    pdf.set_text_color(24, 54, 97)
    pdf.cell(84, 5, "ÉMETTEUR (AUTO-ENTREPRENEUR)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(13)
    pdf.set_font(police, "B", 11)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(84, 6, profil.get("nom_entreprise", ""), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(13)
    pdf.set_font(police, "", 9)
    pdf.cell(84, 5, f"ICE : {profil.get('ice', '')}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(13)
    pdf.cell(84, 5, f"{profil.get('ville', '')} - Tél : {profil.get('telephone', '')}", new_x="LMARGIN", new_y="NEXT")

    # Bloc Client
    pdf.set_fill_color(245, 247, 250)
    pdf.rect(110, y_debut_blocs, 90, 32, style="F")
    pdf.set_xy(113, y_debut_blocs + 3)
    pdf.set_font(police, "B", 10)
    pdf.set_text_color(24, 54, 97)
    pdf.cell(84, 5, "FACTURÉ À (CLIENT)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(113)
    pdf.set_font(police, "B", 11)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(84, 6, doc_data["client"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(113)
    pdf.set_font(police, "", 9)
    ice_txt = f"ICE : {doc_data['ice_client']}" if doc_data["ice_client"] else "Client Particulier / Non assujetti"
    pdf.cell(84, 5, ice_txt, new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(y_debut_blocs + 40)

    # En-tête du tableau multi-lignes
    pdf.set_fill_color(24, 54, 97)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(police, "B", 10)
    pdf.cell(115, 10, "  Description de la prestation", border=0, fill=True)
    pdf.cell(20, 10, "Qté", border=0, align="C", fill=True)
    pdf.cell(27, 10, "P.U (DH)", border=0, align="R", fill=True)
    pdf.cell(28, 10, "Total (DH)  ", border=0, align="R", fill=True, new_x="LMARGIN", new_y="NEXT")

    # Lignes du tableau avec retour à la ligne automatique
    pdf.set_text_color(0, 0, 0)
    pdf.set_font(police, "", 10)
    lignes = doc_data.get("lignes", [])
    total_general = 0.0

    for idx, item in enumerate(lignes):
        desc = str(item.get("description", ""))
        qte = float(item.get("quantite", 1))
        pu = float(item.get("prix_unitaire", 0))
        sous_total = qte * pu
        total_general += sous_total

        y_avant = pdf.get_y()
        pdf.set_xy(10, y_avant + 2)
        pdf.multi_cell(113, 6, desc)
        y_apres = pdf.get_y()
        hauteur_ligne = max(y_apres - y_avant + 2, 10)

        # Afficher Qté, PU et Sous-total alignés en haut de la ligne
        pdf.set_xy(125, y_avant + 2)
        pdf.cell(20, 6, f"{int(qte) if qte.is_integer() else qte}", align="C")
        pdf.cell(27, 6, f"{pu:,.2f}", align="R")
        pdf.cell(28, 6, f"{sous_total:,.2f}  ", align="R")

        # Ligne de séparation fine en bas de chaque prestation
        pdf.set_draw_color(220, 220, 220)
        pdf.line(10, y_avant + hauteur_ligne, 200, y_avant + hauteur_ligne)
        pdf.set_y(y_avant + hauteur_ligne)

    pdf.ln(6)

    # Encadré TOTAL NET À PAYER à droite
    pdf.set_x(115)
    pdf.set_fill_color(24, 54, 97)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(police, "B", 11)
    pdf.cell(45, 11, "  TOTAL NET À PAYER", fill=True)
    pdf.cell(40, 11, f"{total_general:,.2f} MAD  ", align="R", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # Montant en toutes lettres (Obligatoire/Usage au Maroc)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font(police, "B", 9)
    pdf.cell(0, 6, f"Arrêté le présent {doc_data['type_doc'].lower()} à la somme de :", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(police, "I", 10)
    pdf.cell(0, 6, montant_en_lettres(total_general), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # Mention légale Auto-entrepreneur Maroc + Pied de page
    pdf.set_font(police, "I", 9)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(0, 6, "TVA non applicable, article 89 du CGI (Régime Auto-Entrepreneur Maroc).", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    pdf.set_font(police, "", 8)
    pdf.cell(0, 6, "Document généré avec TAMAM AI - tamam-ai.streamlit.app", align="C")

    return bytes(pdf.output())

if "user" not in st.session_state:
    st.session_state["user"] = None
if "session" not in st.session_state:
    st.session_state["session"] = None

st.title("📄 TAMAM AI")
if st.session_state["user"] is None:
    st.subheader("Votre assistant intelligent de facturation au Maroc")
    onglet_connexion, onglet_inscription = st.tabs(["🔑 Se connecter", "📝 Créer un compte gratuit"])

    with onglet_connexion:
        with st.form("form_connexion"):
            email_login = st.text_input("Email")
            pass_login = st.text_input("Mot de passe", type="password")
            submit_login = st.form_submit_button("Connexion", type="primary")
            
            if submit_login:
                try:
                    res = supabase.auth.sign_in_with_password({"email": email_login.strip(), "password": pass_login})
                    st.session_state["user"] = res.user
                    st.session_state["session"] = res.session
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur de connexion : {e}")

    with onglet_inscription:
        st.write("Créez votre compte pour sauvegarder vos devis/factures et suivre votre plafond annuel.")
        with st.form("form_inscription"):
            email_reg = st.text_input("Email professionnel")
            pass_reg = st.text_input("Mot de passe (6 caractères min.)", type="password")
            nom_reg = st.text_input("Nom ou Nom commercial (ex: Khawla Consulting)")
            ice_reg = st.text_input("Votre ICE (15 chiffres)", max_chars=15)
            ville_reg = st.selectbox("Ville", ["Casablanca", "Rabat", "Tanger", "Marrakech", "Fès", "Agadir", "Autre"])
            tel_reg = st.text_input("Téléphone (ex: 0600000000)")
            secteur_reg = st.selectbox("Secteur d'activité", ["IT / Développement", "Design / Marketing", "Conseil / Formation", "E-commerce", "Artisanat / BTP", "Autre"])
            
            consentement = st.checkbox("J'accepte de recevoir des offres partenaires adaptées à mon activité (comptabilité, financement participatif, outils pros) — conforme loi 09-08.")
            submit_reg = st.form_submit_button("Créer mon compte TAMAM", type="primary")

            if submit_reg:
                if len(ice_reg.strip()) != 15 or not ice_reg.strip().isdigit():
                    st.error("⚠️ L'ICE doit contenir exactement 15 chiffres.")
                elif not nom_reg.strip() or not email_reg.strip() or len(pass_reg) < 6:
                    st.error("⚠️ Veuillez remplir tous les champs obligatoires (Email, Nom et Mot de passe de 6 caractères min.).")
                else:
                    try:
                        res = supabase.auth.sign_up({
                            "email": email_reg.strip(),
                            "password": pass_reg,
                            "options": {
                                "data": {
                                    "nom_entreprise": nom_reg.strip(),
                                    "ice": ice_reg.strip(),
                                    "ville": ville_reg,
                                    "telephone": tel_reg.strip(),
                                    "secteur_activite": secteur_reg,
                                    "consentement_offres_halal": consentement
                                }
                            }
                        })
                        if res.session:
                            st.session_state["user"] = res.user
                            st.session_state["session"] = res.session
                            st.success("✅ Compte créé avec succès !")
                            st.rerun()
                        else:
                            st.success("✅ Compte créé ! Vérifiez votre boîte e-mail pour confirmer votre compte, puis connectez-vous.")
                    except Exception as e:
                        st.error(f"Erreur lors de l'inscription : {e}")
else:
    user_id = st.session_state["user"].id
    
    profil_res = supabase.table("profiles").select("*").eq("id", user_id).execute()
    profil = profil_res.data[0] if profil_res.data else {}

    docs_res = supabase.table("documents").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    docs = docs_res.data if docs_res.data else []

    st.sidebar.header(f"👋 {profil.get('nom_entreprise', 'Bienvenue')}")
    st.sidebar.write(f"**ICE :** {profil.get('ice', '')}")
    st.sidebar.write(f"**Ville :** {profil.get('ville', '')}")
    
    total_facture = sum(float(d["montant_dh"]) for d in docs if d["type_doc"].lower() == "facture")
    plafond = 200000.0
    st.sidebar.divider()
    st.sidebar.subheader("📊 Suivi Plafond Annuel")
    st.sidebar.progress(min(total_facture / plafond, 1.0))
    st.sidebar.write(f"**{total_facture:,.2f} DH** / 200 000 DH")
    if total_facture >= 160000:
        st.sidebar.warning("⚠️ Vous approchez du plafond annuel (200k DH). Pensez à consulter un comptable partenaire pour passer en SARL !")

    if st.sidebar.button("🚪 Se déconnecter"):
        supabase.auth.sign_out()
        st.session_state["user"] = None
        st.session_state["session"] = None
        st.rerun()

    st.subheader("✨ Créer un Devis ou une Facture détaillée")
    phrase = st.text_area("Décrivez vos prestations en Darija ou Français :", placeholder="Ex: Facture Maroc Telecom : développement app mobile (8000 DH), design UI/UX (3000 DH) et tests de sécurité (1000 DH)")

    if st.button("Analyser avec l'IA", type="primary"):
        if phrase.strip():
            with st.spinner("Gemini structure vos prestations..."):
                prompt_json = (
                    "Extrais les informations de cette demande en français professionnel et réponds UNIQUEMENT avec un objet JSON valide "
                    "(sans balises markdown) contenant ces 4 clés : "
                    '"type_doc" ("Devis" ou "Facture"), '
                    '"client" (nom du client), '
                    '"ice_client" (ICE à 15 chiffres si grande entreprise marocaine connue avec certitude, sinon ""), '
                    '"lignes" (une liste d\'objets représentant chaque prestation distincte, chacun avec "description", "quantite" (nombre), "prix_unitaire" (nombre en DH). Si un seul montant global est donné pour plusieurs tâches, répartis-le logiquement ou crée une ligne par tâche). '
                    f"Demande : {phrase}"
                )
                texte_ia, erreur_detail = appeler_gemini_direct(prompt_json)
                if texte_ia:
                    texte_propre = texte_ia.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                    try:
                        st.session_state["doc_ia"] = json.loads(texte_propre)
                    except Exception:
                        st.error("Réponse IA mal formatée, veuillez réessayer.")
                else:
                    st.error(f"Erreur IA : {erreur_detail}")

    if "doc_ia" in st.session_state:
        st.divider()
        st.info("⚠️ Vérifiez et ajustez les lignes ci-dessous avant de générer le PDF :")
        doc = st.session_state["doc_ia"]
        
        col1, col2 = st.columns(2)
        with col1:
            type_final = st.selectbox("Type", ["Devis", "Facture"], index=0 if str(doc.get("type_doc", "")).lower() == "devis" else 1)
            client_final = st.text_input("Client", value=str(doc.get("client", "")))
        with col2:
            ice_client_final = st.text_input("ICE Client (Optionnel)", value=str(doc.get("ice_client", "")), max_chars=15)

        st.write("**Détail des prestations :**")
        lignes_ia = doc.get("lignes", [{"description": "", "quantite": 1, "prix_unitaire": 0.0}])
        lignes_modifiees = []
        total_calcule = 0.0

        for i, l in enumerate(lignes_ia):
            c1, c2, c3 = st.columns([4, 1, 2])
            with c1:
                desc_i = st.text_input(f"Prestation {i+1}", value=str(l.get("description", "")), key=f"desc_{i}")
            with c2:
                qte_i = st.number_input("Qté", value=float(l.get("quantite", 1)), min_value=0.1, step=1.0, key=f"qte_{i}")
            with c3:
                pu_i = st.number_input("Prix Unit. (DH)", value=float(l.get("prix_unitaire", 0.0)), min_value=0.0, step=100.0, key=f"pu_{i}")
            if desc_i.strip():
                lignes_modifiees.append({"description": desc_i, "quantite": qte_i, "prix_unitaire": pu_i})
                total_calcule += qte_i * pu_i

        st.markdown(f"### 💰 Total calculé : **{total_calcule:,.2f} MAD**")

        if st.button("💾 Valider, Enregistrer et Préparer le PDF", type="primary"):
            try:
                numero_doc = f"2026-{len(docs) + 1:03d}"
                resume_services = " | ".join([f"{l['description']} ({l['quantite']}x{l['prix_unitaire']} DH)" for l in lignes_modifiees])
                supabase.table("documents").insert({
                    "user_id": user_id,
                    "numero_doc": numero_doc,
                    "type_doc": type_final,
                    "client_nom": client_final,
                    "client_ice": ice_client_final,
                    "service_description": resume_services,
                    "montant_dh": total_calcule
                }).execute()
                
                doc_final = {
                    "type_doc": type_final,
                    "client": client_final,
                    "ice_client": ice_client_final,
                    "lignes": lignes_modifiees
                }
                st.session_state["pdf_pret"] = creer_pdf(profil, doc_final, numero_doc)
                st.session_state["pdf_nom"] = f"{type_final.lower()}_{numero_doc}_{client_final.replace(' ', '_')}.pdf"
                st.success("✅ Document enregistré et PDF professionnel généré !")
                st.rerun()
            except Exception as e:
                st.error(f"Erreur lors de l'enregistrement : {e}")

    if "pdf_pret" in st.session_state:
        st.download_button("📥 Télécharger le PDF professionnel", data=st.session_state["pdf_pret"], file_name=st.session_state["pdf_nom"], mime="application/pdf")

    if docs:
        st.divider()
        st.subheader("📂 Mes Devis & Factures enregistrés")
        for d in docs:
            st.write(f"**{d['numero_doc']}** | {d['type_doc']} — **{d['client_nom']}** : {d['montant_dh']} DH *({d['service_description']})*")
