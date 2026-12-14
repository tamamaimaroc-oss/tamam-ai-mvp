import os
import json
import time
from datetime import datetime
import requests
import streamlit as st
from dotenv import load_dotenv
from fpdf import FPDF
from supabase import create_client, Client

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
        payload = {
            "contents": [{"parts": [{"text": prompt_texte}]}]
        }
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

def creer_pdf(profil, doc_data, numero_doc):
    pdf = FPDF()
    pdf.add_page()
    
    chemin_arial = r"C:\Windows\Fonts\arial.ttf"
    if os.path.exists(chemin_arial):
        pdf.add_font("ArialUnicode", "", chemin_arial)
        pdf.add_font("ArialUnicode", "B", r"C:\Windows\Fonts\arialbd.ttf")
        pdf.add_font("ArialUnicode", "I", r"C:\Windows\Fonts\ariali.ttf")
        police = "ArialUnicode"
    else:
        police = "Helvetica"

    pdf.set_font(police, "B", 16)
    pdf.cell(0, 10, profil.get("nom_entreprise", "Auto-Entrepreneur"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(police, "", 10)
    pdf.cell(0, 6, f"ICE : {profil.get('ice', '')} | Ville : {profil.get('ville', '')} | Tél : {profil.get('telephone', '')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)

    pdf.set_font(police, "B", 14)
    date_jour = datetime.now().strftime("%d/%m/%Y")
    pdf.cell(0, 10, f"{doc_data['type_doc'].upper()} N° {numero_doc} - Date : {date_jour}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    pdf.set_font(police, "B", 11)
    pdf.cell(0, 8, f"Client : {doc_data['client']}", new_x="LMARGIN", new_y="NEXT")
    if doc_data["ice_client"]:
        pdf.set_font(police, "", 10)
        pdf.cell(0, 6, f"ICE Client : {doc_data['ice_client']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)

    pdf.set_fill_color(230, 230, 230)
    pdf.set_font(police, "B", 11)
    pdf.cell(140, 10, "Description de la prestation", border=1, fill=True)
    pdf.cell(50, 10, "Montant (MAD)", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font(police, "", 11)
    pdf.cell(140, 12, doc_data["service"], border=1)
    pdf.cell(50, 12, f"{doc_data['montant_dh']:.2f} DH", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)

    pdf.set_font(police, "I", 9)
    pdf.cell(0, 6, "TVA non applicable, article 89 du CGI (Régime Auto-Entrepreneur).", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(15)
    pdf.set_font(police, "", 8)
    pdf.cell(0, 6, "Document généré gratuitement avec TAMAM AI", align="C")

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

    st.subheader("✨ Créer un Devis ou une Facture")
    phrase = st.text_area("Décrivez votre document en Darija ou Français :", placeholder="Ex: Sawab facture l-Maroc Telecom dial 5000 DH 3la développement site web")

    if st.button("Analyser avec l'IA", type="primary"):
        if phrase.strip():
            with st.spinner("Gemini prépare votre document..."):
                prompt_json = (
                    "Extrais les informations de cette demande en français propre et réponds UNIQUEMENT avec un objet JSON valide "
                    "(sans balises markdown, sans texte avant ni après) contenant exactement ces 5 clés : "
                    '"type_doc" ("Devis" ou "Facture"), '
                    '"client" (nom du client), '
                    '"ice_client" (ICE à 15 chiffres si grande entreprise marocaine connue avec certitude, sinon ""), '
                    '"service" (description propre), '
                    '"montant_dh" (nombre décimal sans texte). '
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
        st.info("⚠️ Vérifiez les informations avant d'enregistrer et télécharger :")
        doc = st.session_state["doc_ia"]
        
        col1, col2 = st.columns(2)
        with col1:
            type_final = st.selectbox("Type", ["Devis", "Facture"], index=0 if str(doc.get("type_doc", "")).lower() == "devis" else 1)
            client_final = st.text_input("Client", value=str(doc.get("client", "")))
        with col2:
            ice_client_final = st.text_input("ICE Client (Optionnel)", value=str(doc.get("ice_client", "")), max_chars=15)
            montant_final = st.number_input("Montant (MAD)", value=float(doc.get("montant_dh", 0.0)), min_value=0.0, step=100.0)
        service_final = st.text_input("Prestation", value=str(doc.get("service", "")))

        if st.button("💾 Valider, Enregistrer et Préparer le PDF", type="primary"):
            try:
                numero_doc = f"2026-{len(docs) + 1:03d}"
                supabase.table("documents").insert({
                    "user_id": user_id,
                    "numero_doc": numero_doc,
                    "type_doc": type_final,
                    "client_nom": client_final,
                    "client_ice": ice_client_final,
                    "service_description": service_final,
                    "montant_dh": montant_final
                }).execute()
                
                doc_final = {"type_doc": type_final, "client": client_final, "ice_client": ice_client_final, "service": service_final, "montant_dh": montant_final}
                st.session_state["pdf_pret"] = creer_pdf(profil, doc_final, numero_doc)
                st.session_state["pdf_nom"] = f"{type_final.lower()}_{numero_doc}_{client_final.replace(' ', '_')}.pdf"
                st.success("✅ Document enregistré dans votre base de données !")
                st.rerun()
            except Exception as e:
                st.error(f"Erreur lors de l'enregistrement : {e}")

    if "pdf_pret" in st.session_state:
        st.download_button("📥 Télécharger le PDF généré", data=st.session_state["pdf_pret"], file_name=st.session_state["pdf_nom"], mime="application/pdf")

    if docs:
        st.divider()
        st.subheader("📂 Mes Devis & Factures enregistrés")
        for d in docs:
            st.write(f"**{d['numero_doc']}** | {d['type_doc']} — **{d['client_nom']}** : {d['montant_dh']} DH *({d['service_description']})*")
