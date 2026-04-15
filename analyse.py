import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from datetime import datetime

# ── CHARGEMENT ──────────────────────────────────────────────
df = pd.read_excel("jira_export_synthetique_v2.xlsx", sheet_name="Export Jira")

# Nettoyage
df["Sous-type"]        = df["Sous-type"].fillna("Non renseigné")
df["Team"]             = df["Team"].fillna("Non renseigné")
df["Poste de travail"] = df["Poste de travail"].fillna("Non renseigné")
df["Création"]         = pd.to_datetime(df["Création"])
df["Résolue"]          = pd.to_datetime(df["Résolue"], errors="coerce")

VERSION_ACTUELLE = "R29"
PRIORITES        = ["Bloquant", "Critique", "Important", "Mineur"]
COULEURS_PRIO    = {"Bloquant": "#E63946", "Critique": "#F4A261",
                    "Important": "#457B9D", "Mineur":   "#A8DADC"}

# ── KPI 1 — STOCK OUVERT PAR PRIORITÉ ───────────────────────
df_ouvert = df[df["État"] != "Fermée"]
stock_prio = df_ouvert["Priorité"].value_counts().reindex(PRIORITES, fill_value=0)

# ── KPI 2 — ÉVOLUTION DANS LE TEMPS ─────────────────────────
df["semaine"] = df["Création"].dt.to_period("W").apply(lambda r: r.start_time)
ouvertes_par_semaine = df.groupby("semaine").size().cumsum().rename("Ouvertes cumulées")

fermes_df = df[df["Résolue"].notna()].copy()
fermes_df["semaine_fermeture"] = fermes_df["Résolue"].dt.to_period("W").apply(lambda r: r.start_time)
fermes_par_semaine = fermes_df.groupby("semaine_fermeture").size().cumsum().rename("Fermées cumulées")

evolution = pd.DataFrame({
    "Ouvertes cumulées": ouvertes_par_semaine,
    "Fermées cumulées":  fermes_par_semaine
}).ffill().fillna(0)

# ── KPI 3 — ANOMALIES PAR POSTE ET PRIORITÉ ─────────────────
poste_prio = df_ouvert.groupby(["Poste de travail", "Priorité"]).size().unstack(
    fill_value=0).reindex(columns=PRIORITES, fill_value=0)
poste_prio = poste_prio[poste_prio.index != "Non renseigné"]

# ── KPI 4 — HÉRITAGE VERSIONS ────────────────────────────────
def categorie_version(v):
    if v == VERSION_ACTUELLE:
        return "R29 (actuelle)"
    elif v == "R28":
        return "R28 (N-1)"
    else:
        return "Antérieure (N-2+)"

df["Origine"] = df["Affecte la/les version(s)"].apply(categorie_version)
heritage = df.groupby("Origine")["Priorité"].value_counts().unstack(
    fill_value=0).reindex(columns=PRIORITES, fill_value=0)

# ── KPI 5 — TAUX RÉSOLUTION PAR ÉQUIPE ──────────────────────
equipe_stats = df[df["Team"] != "Non renseigné"].groupby("Team").apply(
    lambda x: round(len(x[x["État"] == "Fermée"]) / len(x) * 100, 1)
).rename("Taux résolution %")

# ── KPI 6 — TOP 10 ANOMALIES LES PLUS ANCIENNES NON RÉSOLUES
df_top10 = df_ouvert[df_ouvert["Priorité"].isin(["Bloquant", "Critique"])].copy()
df_top10["Âge (jours)"] = (datetime.now() - df_top10["Création"]).dt.days
df_top10 = df_top10.nlargest(10, "Âge (jours)")[["Clé", "Résumé", "Priorité", "Team", "Âge (jours)"]]

# ── GRAPHIQUES ───────────────────────────────────────────────
fig = plt.figure(figsize=(18, 20))
fig.suptitle("Rapport anomalies — Release R29", fontsize=18, fontweight="bold", y=1.01)

# G1 — Stock ouvert par priorité
ax1 = fig.add_subplot(3, 2, 1)
bars = ax1.bar(stock_prio.index, stock_prio.values,
               color=[COULEURS_PRIO[p] for p in stock_prio.index])
ax1.set_title("Stock ouvert par priorité")
ax1.set_ylabel("Nombre d'anomalies")
for bar, val in zip(bars, stock_prio.values):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
             str(val), ha='center', fontweight='bold')

# G2 — Évolution dans le temps
ax2 = fig.add_subplot(3, 2, 2)
ax2.plot(evolution.index, evolution["Ouvertes cumulées"],
         color="#E63946", linewidth=2, marker="o", markersize=4, label="Ouvertes")
ax2.plot(evolution.index, evolution["Fermées cumulées"],
         color="#2A9D8F", linewidth=2, marker="o", markersize=4, label="Fermées")
ax2.fill_between(evolution.index,
                 evolution["Ouvertes cumulées"], evolution["Fermées cumulées"],
                 alpha=0.1, color="#E63946")
ax2.set_title("Évolution ouvertes vs fermées")
ax2.legend()
ax2.tick_params(axis='x', rotation=30)

# G3 — Par poste et priorité
ax3 = fig.add_subplot(3, 2, 3)
poste_prio.plot(kind="barh", stacked=True, ax=ax3,
                color=[COULEURS_PRIO[p] for p in PRIORITES])
ax3.set_title("Anomalies par poste de travail")
ax3.set_xlabel("Nombre d'anomalies")
ax3.legend(title="Priorité", bbox_to_anchor=(1, 1))

# G4 — Héritage versions
ax4 = fig.add_subplot(3, 2, 4)
heritage.plot(kind="bar", stacked=True, ax=ax4,
              color=[COULEURS_PRIO[p] for p in PRIORITES])
ax4.set_title("Anomalies par origine de version")
ax4.set_ylabel("Nombre")
ax4.tick_params(axis='x', rotation=15)
ax4.legend(title="Priorité", bbox_to_anchor=(1, 1))

# G5 — Taux résolution par équipe
ax5 = fig.add_subplot(3, 2, 5)
equipe_stats.sort_values().plot(kind="barh", ax=ax5, color="#264653")
ax5.set_title("Taux de résolution par équipe (%)")
ax5.set_xlabel("%")
for i, (val, name) in enumerate(zip(equipe_stats.sort_values(),
                                     equipe_stats.sort_values().index)):
    ax5.text(val + 0.3, i, f"{val}%", va='center')

# G6 — Répartition sous-type
ax6 = fig.add_subplot(3, 2, 6)
st = df["Sous-type"].value_counts()
ax6.pie(st.values, labels=st.index, autopct="%1.0f%%", startangle=90,
        colors=["#E63946", "#F4A261", "#457B9D", "#A8DADC", "#2A9D8F"])
ax6.set_title("Répartition par type d'anomalie")

plt.tight_layout()
plt.savefig("rapport_anomalies.png", dpi=150, bbox_inches="tight")
print("✅ Graphiques générés")

# ── GÉNÉRATION HTML ──────────────────────────────────────────
total        = len(df)
total_ouvert = len(df_ouvert)
nb_bloquant  = stock_prio.get("Bloquant", 0)
nb_critique  = stock_prio.get("Critique", 0)
nb_fermes    = len(df[df["État"] == "Fermée"])
taux_res     = round(nb_fermes / total * 100, 1)

# Tableau top 10
lignes_top10 = ""
for _, row in df_top10.iterrows():
    couleur = COULEURS_PRIO.get(row["Priorité"], "#888")
    lignes_top10 += f"""
    <tr>
      <td><code>{row['Clé']}</code></td>
      <td>{row['Résumé'][:60]}...</td>
      <td><span style="color:{couleur};font-weight:bold">{row['Priorité']}</span></td>
      <td>{row['Team']}</td>
      <td>{row['Âge (jours)']} j</td>
    </tr>"""

html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <title>Rapport anomalies R29</title>
  <style>
    body    {{ font-family: Arial, sans-serif; margin: 40px;
               background: #f5f5f5; color: #333; }}
    h1      {{ color: #264653; }}
    h2      {{ color: #264653; margin-top: 40px; border-bottom: 2px solid #264653;
               padding-bottom: 6px; }}
    .kpis   {{ display: flex; gap: 20px; margin: 30px 0; flex-wrap: wrap; }}
    .kpi    {{ background: white; border-radius: 8px; padding: 20px 30px;
               box-shadow: 0 2px 6px rgba(0,0,0,0.1); text-align: center;
               min-width: 130px; flex: 1; }}
    .valeur {{ font-size: 2.2em; font-weight: bold; }}
    .label  {{ font-size: 0.85em; color: #888; margin-top: 4px; }}
    .card   {{ background: white; border-radius: 8px; padding: 24px;
               box-shadow: 0 2px 6px rgba(0,0,0,0.1); margin-top: 24px; }}
    img     {{ width: 100%; border-radius: 4px; }}
    table   {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th      {{ background: #264653; color: white; padding: 10px;
               text-align: left; font-size: 0.9em; }}
    td      {{ padding: 9px 10px; border-bottom: 1px solid #eee;
               font-size: 0.88em; }}
    tr:hover td {{ background: #f9f9f9; }}
    footer  {{ margin-top: 40px; font-size: 0.8em; color: #aaa;
               text-align: center; }}
  </style>
</head>
<body>
  <h1>📊 Rapport anomalies — Release {VERSION_ACTUELLE}</h1>
  <p>Généré automatiquement · {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>

  <div class="kpis">
    <div class="kpi">
      <div class="valeur">{total}</div>
      <div class="label">Total anomalies</div>
    </div>
    <div class="kpi">
      <div class="valeur" style="color:#457B9D">{total_ouvert}</div>
      <div class="label">Stock ouvert</div>
    </div>
    <div class="kpi">
      <div class="valeur" style="color:#E63946">{nb_bloquant}</div>
      <div class="label">Bloquantes</div>
    </div>
    <div class="kpi">
      <div class="valeur" style="color:#F4A261">{nb_critique}</div>
      <div class="label">Critiques</div>
    </div>
    <div class="kpi">
      <div class="valeur" style="color:#2A9D8F">{taux_res}%</div>
      <div class="label">Taux résolution</div>
    </div>
  </div>

  <div class="card">
    <img src="rapport_anomalies.png" alt="Graphiques">
  </div>

  <h2>🔴 Top 10 — Bloquantes & Critiques les plus anciennes</h2>
  <div class="card">
    <table>
      <thead>
        <tr><th>Clé</th><th>Résumé</th><th>Priorité</th>
            <th>Équipe</th><th>Âge</th></tr>
      </thead>
      <tbody>{lignes_top10}</tbody>
    </table>
  </div>

  <footer>jira-release-reporter · données synthétiques · 
  généré le {datetime.now().strftime('%d/%m/%Y')}</footer>
</body>
</html>"""

with open("rapport.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ Rapport HTML généré : rapport.html")
print(f"   {total} anomalies · {total_ouvert} ouvertes · "
      f"{nb_bloquant} bloquantes · taux résolution {taux_res}%")