====================================================
GUIDE D'INSTALLATION ET DE LANCEMENT - TAMAM AI
====================================================

1. PRÉREQUIS SUR LE NOUVEAU PC :
   - Installer Python depuis python.org (cocher "Add python.exe to PATH")

2. OUVRIR LE TERMINAL (CMD / POWERSHELL) DANS CE DOSSIER :
   - Cliquer dans la barre d'adresse du dossier, taper "cmd" et appuyer sur Entrée.

3. INSTALLER TOUTES LES BIBLIOTHÈQUES EN UNE SEULE COMMANDE :
   py -m pip install -r requirements.txt

   (Ou individuellement si besoin :)
   py -m pip install streamlit requests python-dotenv fpdf2 supabase

4. VÉRIFIER LE FICHIER .env :
   - S'assurer que le fichier ".env" est présent dans ce dossier avec les 3 clés :
     GEMINI_API_KEY="..."
     SUPABASE_URL="..."
     SUPABASE_KEY="..."

5. LANCER L'APPLICATION WEB :
   py -m streamlit run app.py
