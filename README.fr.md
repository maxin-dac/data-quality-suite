# Data Quality Suite

Français | [English](README.md)

**Data Quality Suite** réunit huit outils de qualité des données dans une seule application Streamlit dotée d'un espace de travail partagé. Vous pouvez profiler un fichier CSV, le nettoyer, rédiger un contrat de données YAML, générer des jeux synthétiques, tester une jointure, comparer deux versions d'un dataset, évaluer le risque de ré-identification et anonymiser les colonnes sensibles au sein d'une même session locale.

L'interface est entièrement bilingue (français / anglais) et la langue peut être changée à tout moment depuis la barre latérale.

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white)
![Streamlit 1.44+](https://img.shields.io/badge/Streamlit-1.44%2B-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![pandas 2.2+](https://img.shields.io/badge/pandas-2.2%2B-150458?style=flat&logo=pandas&logoColor=white)
![Licence : MIT](https://img.shields.io/badge/Licence-MIT-green?style=flat)
[![Version](https://img.shields.io/github/v/release/maxin-dac/data-quality-suite?display_name=tag)](https://github.com/maxin-dac/data-quality-suite/releases/latest)

![Aperçu de Data Quality Suite](screenshots/aperçu.png)

## Les 8 outils inclus

Chacun des outils intégrés à la suite existe également sous la forme d'un dépôt indépendant. Vous pouvez consulter leurs dépôts respectifs pour les utiliser séparément ou parcourir leur documentation dédiée :

| Phase | Outil | Rôle | Dépôt |
| --- | --- | --- | --- |
| 1 · Profiler & Nettoyer | **CSV Profiler** | Analyse complète d'un CSV : score de qualité, profil par colonne, corrélations et recommandations. | [csv-profiler](https://github.com/maxin-dac/csv-profiler) |
| 1 · Profiler & Nettoyer | **CSV Cleaner** | Nettoyage guidé : typage, dates, doublons approximatifs, règles de cohérence et export contrôlé. | [csv-cleaner](https://github.com/maxin-dac/csv-cleaner) |
| 2 · Contractualiser & Générer | **Data Contract Studio** | Infère un contrat de données YAML modifiable à partir d'un échantillon et valide n'importe quel CSV dessus. | [data-contract-studio](https://github.com/maxin-dac/data-contract-studio) |
| 2 · Contractualiser & Générer | **Synthetic Data Forge** | Génère des jeux de données synthétiques conformes à un contrat (types, bornes, motifs, valeurs autorisées, taux de nuls). | [synthetic-data-forge](https://github.com/maxin-dac/synthetic-data-forge) |
| 3 · Combiner & Comparer | **Merge Validator** | Simule une jointure avant exécution : couverture des clés, cardinalité, inflation de lignes et fuites de NULL. | [merge-validator](https://github.com/maxin-dac/merge-validator) |
| 3 · Combiner & Comparer | **DataDiff Storyteller** | Compare deux versions d'un jeu de données et résume les évolutions de schéma, volume, distributions et anomalies. | [datadiff-storyteller](https://github.com/maxin-dac/datadiff-storyteller) |
| 4 · Protéger & Se conformer | **Privacy Risk Lens** | Détecte les données sensibles et évalue le risque de ré-identification (k-anonymité). | [privacy-risk-lens](https://github.com/maxin-dac/privacy-risk-lens) |
| 4 · Protéger & Se conformer | **PII Redactor** | Applique des mesures de protection : masquage, tokenisation, généralisation et k-anonymité ciblée. | [pii-redactor](https://github.com/maxin-dac/pii-redactor) |

## Espace de travail partagé

Pour éviter d'exporter et de réimporter manuellement vos fichiers CSV ou YAML entre chaque étape, la suite propose un **Espace de travail** accessible depuis la barre latérale et la page d'accueil :

1. **Enregistrer un résultat :** dans la section *Enregistrer dans l'espace de travail* d'un outil (Import / Export), déposez un jeu de données ou un contrat YAML.
2. **Le réutiliser immédiatement :** dans l'outil suivant, ouvrez *Charger depuis l'espace de travail* pour le récupérer en un clic (ou sélectionnez une paire de fichiers dans DataDiff Storyteller et Merge Validator).
3. **Suivre l'origine :** chaque élément conservé affiche son nom, sa taille, l'outil qui l'a produit et l'heure d'ajout.

Un enchaînement classique suit les quatre phases au fil de la session :

```text
1. Profiler & Nettoyer         CSV Profiler ──▶ CSV Cleaner
2. Contractualiser & Générer   Data Contract Studio ──▶ Synthetic Data Forge
3. Combiner & Comparer         Merge Validator ──▶ DataDiff Storyteller
4. Protéger & Se conformer     Privacy Risk Lens ──▶ PII Redactor
```

Lorsque vous passez d'un outil à un autre dans la barre latérale, l'état interne de l'outil précédent est réinitialisé afin d'éviter toute interférence, tandis que l'espace de travail et la langue choisie restent conservés.

## Démo en ligne

Tester l'application en ligne

<p align="left">
  <a href="https://data-quality-suite.streamlit.app/" target="_blank">
    <img src="https://img.shields.io/badge/Ouvrir_Streamlit_Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Ouvrir Streamlit Cloud" />
  </a>
</p>

## Installation et lancement en local

Nécessite **Python 3.11+**.

```bash
git clone https://github.com/maxin-dac/data-quality-suite.git
cd data-quality-suite

# Linux / macOS
python -m venv .venv
source .venv/bin/activate

# Windows (PowerShell)
# python -m venv .venv
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
streamlit run app.py
```

L'application est ensuite accessible sur `http://localhost:8501`.

## Lancement avec Docker

```bash
docker build -t data-quality-suite .
docker run -p 8501:8501 data-quality-suite
```

## Structure du projet

```text
app.py                      # Point d'entrée Streamlit, barre latérale et page d'accueil
ui/                         # En-tête commun, onglets des outils, thème et espace de travail
i18n/                       # Traductions FR/EN de la suite
assets/                     # Feuilles de style de la suite et de l'accueil
tools/
  registry.py               # Métadonnées des outils, phases et chargement à la demande
  csv_profiler/             # Paquets des outils (pages, moteur métier, i18n, tests)
  csv_cleaner/
  data_contract_studio/
  synthetic_data_forge/
  merge_validator/
  datadiff_storyteller/
  privacy_risk_lens/
  pii_redactor/
.streamlit/config.toml      # Configuration Streamlit (limite d'upload 200 Mo, télémétrie désactivée)
```

Pour exécuter les tests unitaires embarqués dans les outils :

```bash
python -m pytest tools -q
```

## Confidentialité et limites

- **Traitement local en mémoire :** les fichiers chargés restent dans votre session Streamlit locale et ne sont transmis à aucun service externe. La collecte de statistiques Streamlit est désactivée dans `.streamlit/config.toml`.
- **Durée de vie de la session :** l'espace de travail vit en mémoire le temps de la session et est vidé à la fermeture ou au rechargement de l'onglet. Notez que CSV Cleaner et Data Contract Studio conservent chacun un fichier de reprise local (`.streamlit/session_<outil>.json`) sur disque en exécution locale.
- **Limites de taille :** la limite d'envoi par défaut est fixée à 200 Mo ; certains outils échantillonnent ou plafonnent les volumes très élevés pour garder l'interface réactive (voir le dépôt de chaque outil pour ses limites propres).
- **Aide à la décision :** les scores de qualité, résumés de différences et indicateurs de risque servent à éclairer l'analyse et ne valent pas certification réglementaire ou validation de mise en production.

## Licence

Licence MIT — voir [LICENSE](LICENSE).

## Auteur

**Maxime NDACLEU** — Data Analyst & BI

[![GitHub](https://img.shields.io/badge/GitHub-maxin--dac-181717?style=flat&logo=github&logoColor=white)](https://github.com/maxin-dac)
![LinkedIn](https://img.shields.io/badge/LinkedIn-maximendacleu-0A66C2?style=flat&logo=linkedin&logoColor=white)
