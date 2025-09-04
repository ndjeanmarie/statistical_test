from flask import Flask, render_template, request
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
import os
import uuid

app = Flask(__name__)

# Répertoire pour sauvegarder les graphiques
GRAPH_DIR = "static"
if not os.path.exists(GRAPH_DIR):
    os.makedirs(GRAPH_DIR)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/t_test", methods=["POST"])
def t_test():
    try:
        # Récupération des données
        data1 = request.form.get("echantillon1")
        data2 = request.form.get("echantillon2")
        alpha = float(request.form.get("alpha"))

        if data1 and data2:
            sample1 = np.array([float(x) for x in data1.split(",")])
            sample2 = np.array([float(x) for x in data2.split(",")])
        else:
            return "⚠️ Veuillez entrer deux échantillons."

        # Test t
        stat, p_value = stats.ttest_ind(sample1, sample2)

        conclusion = "Rejeter H0" if p_value < alpha else "Ne pas rejeter H0"

        # Graphique boxplot
        filename = f"plot_{uuid.uuid4().hex}.png"
        filepath = os.path.join(GRAPH_DIR, filename)
        plt.figure()
        plt.boxplot([sample1, sample2], labels=["Échantillon 1", "Échantillon 2"])
        plt.title("Comparaison des échantillons (T-test)")
        plt.savefig(filepath)
        plt.close()

        result = {"stat": round(stat, 3), "p_value": round(p_value, 4),
                  "conclusion": conclusion, "plot": filename}
        return render_template("result.html", test_type="T-test", result=result)

    except Exception as e:
        return str(e)


@app.route("/anova", methods=["POST"])
def anova():
    try:
        data = request.form.get("echantillons")
        alpha = float(request.form.get("alpha"))

        groups = [np.array([float(x) for x in g.split(",")]) for g in data.split(";")]

        # Test ANOVA
        stat, p_value = stats.f_oneway(*groups)

        conclusion = "Rejeter H0" if p_value < alpha else "Ne pas rejeter H0"

        # Graphique boxplot
        filename = f"plot_{uuid.uuid4().hex}.png"
        filepath = os.path.join(GRAPH_DIR, filename)
        plt.figure()
        plt.boxplot(groups)
        plt.title("Comparaison des groupes (ANOVA)")
        plt.savefig(filepath)
        plt.close()

        result = {"stat": round(stat, 3), "p_value": round(p_value, 4),
                  "conclusion": conclusion, "plot": filename}
        return render_template("result.html", test_type="ANOVA", result=result)

    except Exception as e:
        return str(e)


@app.route("/chi2", methods=["POST"])
def chi2():
    try:
        data = request.form.get("tableau")
        alpha = float(request.form.get("alpha"))

        # Transformation en tableau numpy
        rows = data.strip().split(";")
        tableau = [list(map(int, r.split(","))) for r in rows]
        obs = np.array(tableau)

        # Test Chi²
        stat, p_value, dof, expected = stats.chi2_contingency(obs)

        conclusion = "Rejeter H0" if p_value < alpha else "Ne pas rejeter H0"

        # Graphique heatmap (fréquences observées)
        filename = f"plot_{uuid.uuid4().hex}.png"
        filepath = os.path.join(GRAPH_DIR, filename)
        plt.figure()
        plt.imshow(obs, cmap="Blues", aspect="auto")
        plt.colorbar(label="Fréquences observées")
        plt.title("Tableau de contingence (Chi²)")
        plt.savefig(filepath)
        plt.close()

        result = {"stat": round(stat, 3), "p_value": round(p_value, 4),
                  "conclusion": conclusion, "plot": filename}
        return render_template("result.html", test_type="Chi²", result=result)

    except Exception as e:
        return str(e)


if __name__ == "__main__":
    app.run(debug=True)
from flask import Flask, render_template, request
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
import os

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/test", methods=["POST"])
def test():
    test_type = request.form["test_type"]
    alpha = float(request.form.get("alpha", 0.05))

    # Vérification : import CSV ou saisie manuelle
    if "csv_file" in request.files and request.files["csv_file"].filename != "":
        file = request.files["csv_file"]
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(filepath)
        df = pd.read_csv(filepath)

        # On suppose que le CSV contient deux colonnes de données
        data1 = df.iloc[:,0].dropna().values
        data2 = df.iloc[:,1].dropna().values if df.shape[1] > 1 else None
    else:
        # Saisie manuelle
        data1 = list(map(float, request.form["data1"].split(",")))
        data2 = request.form.get("data2")
        if data2:
            data2 = list(map(float, data2.split(",")))

    # Sélection du test
    if test_type == "t-test" and data2 is not None:
        stat, p = stats.ttest_ind(data1, data2)
    elif test_type == "anova":
        stat, p = stats.f_oneway(data1, data2)
    elif test_type == "chi2":
        table = pd.crosstab(data1, data2)
        stat, p, _, _ = stats.chi2_contingency(table)
    else:
        return "Erreur : données insuffisantes pour ce test."

    conclusion = "Rejeter H0" if p < alpha else "Ne pas rejeter H0"

    # Génération d’un graphique simple
    plot_path = None
    if data2 is not None:
        plt.figure()
        plt.boxplot([data1, data2], labels=["Échantillon 1", "Échantillon 2"])
        plt.title(f"{test_type} - Boxplot")
        plot_path = f"static/{test_type}_plot.png"
        plt.savefig(plot_path)
        plt.close()

    result = {
        "stat": round(stat, 4),
        "p_value": round(p, 4),
        "conclusion": conclusion,
        "plot": os.path.basename(plot_path) if plot_path else None
    }

    return render_template("result.html", test_type=test_type, result=result)

if __name__ == "__main__":
    app.run(debug=True)
