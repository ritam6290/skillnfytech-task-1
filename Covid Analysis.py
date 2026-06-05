# ============================================================
# 🌍 COVID-19 Global Case Analysis Dashboard
#    Redesigned UI — Dark Medical Aesthetic
# ============================================================

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import seaborn as sns
import customtkinter as ctk
import geopandas as gpd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.colors import LogNorm
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

try:
    import geodatasets
except ImportError:
    geodatasets = None

# ─────────────────────────────────────────
# Theme Constants
# ─────────────────────────────────────────
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

# Palette
BG_DEEP     = "#080D14"   # deepest background
BG_PANEL    = "#0E1621"   # sidebar / panel bg
BG_CARD     = "#111B2A"   # card surfaces
BG_ELEVATED = "#162032"   # slightly lifted surface
BORDER      = "#1E2E42"   # panel borders
ACCENT_CYAN = "#00D4FF"   # primary accent
ACCENT_GOLD = "#FFB830"   # secondary / warning
DANGER_RED  = "#FF4757"   # deaths / danger
SUCCESS_GRN = "#2ED573"   # recovered / success
TEXT_PRI    = "#E8F0FC"   # primary text
TEXT_SEC    = "#6B82A0"   # secondary / muted text
GRID_LINE   = "#1A2740"   # chart grid

REQUIRED_COLUMNS = {"Date", "Country", "Confirmed", "Deaths", "Recovered"}
DEFAULT_FILE_PATH = r"C:\Users\ritam\OneDrive\Documents\Covid data.txt"

# ─────────────────────────────────────────
# Matplotlib dark theme
# ─────────────────────────────────────────
def apply_chart_theme():
    plt.rcParams.update({
        "figure.facecolor":  BG_CARD,
        "axes.facecolor":    BG_ELEVATED,
        "axes.edgecolor":    BORDER,
        "axes.labelcolor":   TEXT_SEC,
        "axes.titlecolor":   TEXT_PRI,
        "axes.titlesize":    13,
        "axes.titleweight":  "bold",
        "axes.titlepad":     14,
        "axes.spines.top":   False,
        "axes.spines.right": False,
        "axes.grid":         True,
        "grid.color":        GRID_LINE,
        "grid.linestyle":    "--",
        "grid.linewidth":    0.5,
        "grid.alpha":        0.7,
        "xtick.color":       TEXT_SEC,
        "ytick.color":       TEXT_SEC,
        "xtick.labelsize":   9,
        "ytick.labelsize":   9,
        "legend.facecolor":  BG_CARD,
        "legend.edgecolor":  BORDER,
        "legend.labelcolor": TEXT_PRI,
        "legend.fontsize":   9,
        "text.color":        TEXT_PRI,
        "font.family":       "monospace",
        "figure.dpi":        110,
    })

apply_chart_theme()


# ============================================================
# Main Dashboard
# ============================================================
class CovidDashboard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("COVID-19 · Global Surveillance Dashboard")
        self.geometry("1400x900")
        self.minsize(1100, 750)
        self.configure(fg_color=BG_DEEP)

        self.df          = None
        self.latest_data = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()
        self._build_statusbar()

        self.after(120, self.load_data)

    # ─────────────────────────────────────────────────────────
    # Sidebar
    # ─────────────────────────────────────────────────────────
    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=250, corner_radius=0,
                          fg_color=BG_PANEL,
                          border_width=1, border_color=BORDER)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(99, weight=1)

        # ── Logo block
        logo_frame = ctk.CTkFrame(sb, fg_color="transparent")
        logo_frame.grid(row=0, column=0, padx=20, pady=(22, 6), sticky="ew")

        ctk.CTkLabel(logo_frame, text="◈  COVID-19",
                     font=ctk.CTkFont(family="Courier New", size=18, weight="bold"),
                     text_color=ACCENT_CYAN).pack(anchor="w")
        ctk.CTkLabel(logo_frame, text="GLOBAL SURVEILLANCE",
                     font=ctk.CTkFont(family="Courier New", size=9),
                     text_color=TEXT_SEC).pack(anchor="w")

        self._divider(sb, row=1)

        # ── Load dataset
        ctk.CTkButton(
            sb, text="  ⬆  LOAD DATASET",
            font=ctk.CTkFont(family="Courier New", size=11, weight="bold"),
            fg_color=ACCENT_CYAN, text_color=BG_DEEP,
            hover_color="#00AACC", height=36, corner_radius=6,
            command=self.load_data
        ).grid(row=2, column=0, padx=16, pady=(10, 4), sticky="ew")

        # ── Country filter
        self._section_label(sb, "FILTER", row=3)

        self.country_var = ctk.StringVar(value="All")
        self.country_dropdown = ctk.CTkOptionMenu(
            sb, variable=self.country_var,
            values=["All"],
            font=ctk.CTkFont(family="Courier New", size=11),
            fg_color=BG_ELEVATED, button_color=BORDER,
            button_hover_color=ACCENT_CYAN,
            dropdown_fg_color=BG_CARD,
            dropdown_hover_color=BG_ELEVATED,
            text_color=TEXT_PRI,
            command=lambda _: self.refresh_dashboard(),
        )
        self.country_dropdown.grid(row=4, column=0, padx=16, pady=3, sticky="ew")

        self.search_var = ctk.StringVar()
        search = ctk.CTkEntry(
            sb, textvariable=self.search_var,
            placeholder_text="Search country…",
            font=ctk.CTkFont(family="Courier New", size=11),
            fg_color=BG_ELEVATED, border_color=BORDER,
            text_color=TEXT_PRI, placeholder_text_color=TEXT_SEC,
            height=32, corner_radius=6,
        )
        search.grid(row=5, column=0, padx=16, pady=(3, 8), sticky="ew")
        search.bind("<Return>", lambda e: self.search_country())

        # ── Chart buttons
        self._divider(sb, row=6)
        self._section_label(sb, "VIEWS", row=7)

        chart_items = [
            ("▸  Global Trend",       self.plot_global_trend),
            ("▸  World Choropleth",   self.plot_choropleth),
            ("▸  Top Countries",      self.plot_top_countries),
            ("▸  Mortality Rate",     self.plot_mortality_rate),
            ("▸  Daily New Cases",    self.plot_new_cases),
            ("▸  Recovery vs Deaths", self.plot_scatter),
            ("▸  Multi-Country",      self.plot_multi_country),
            ("▸  Active Cases Area",  self.plot_stacked_area),
            ("▸  Correlation Map",    self.plot_heatmap),
        ]

        for i, (label, cmd) in enumerate(chart_items, start=8):
            btn = ctk.CTkButton(
                sb, text=label,
                font=ctk.CTkFont(family="Courier New", size=11),
                fg_color="transparent", hover_color=BG_ELEVATED,
                border_width=0, text_color=TEXT_PRI,
                anchor="w", height=30,
                command=cmd,
            )
            btn.grid(row=i, column=0, padx=8, pady=1, sticky="ew")

        self._divider(sb, row=18)

        # ── Action buttons
        ctk.CTkButton(
            sb, text="  💾  SAVE CHART",
            font=ctk.CTkFont(family="Courier New", size=11, weight="bold"),
            fg_color=SUCCESS_GRN, text_color=BG_DEEP,
            hover_color="#20B55A", height=34, corner_radius=6,
            command=self.save_chart
        ).grid(row=19, column=0, padx=16, pady=(10, 4), sticky="ew")

        ctk.CTkButton(
            sb, text="  📤  EXPORT CSV",
            font=ctk.CTkFont(family="Courier New", size=11, weight="bold"),
            fg_color=BG_ELEVATED, text_color=ACCENT_CYAN,
            border_width=1, border_color=ACCENT_CYAN,
            hover_color=BG_CARD, height=34, corner_radius=6,
            command=self.export_summary
        ).grid(row=20, column=0, padx=16, pady=4, sticky="ew")

    def _section_label(self, parent, text, row):
        ctk.CTkLabel(parent, text=text,
                     font=ctk.CTkFont(family="Courier New", size=9),
                     text_color=TEXT_SEC).grid(
            row=row, column=0, padx=20, pady=(8, 2), sticky="w")

    def _divider(self, parent, row):
        frame = ctk.CTkFrame(parent, height=1, fg_color=BORDER)
        frame.grid(row=row, column=0, sticky="ew", padx=12, pady=4)

    # ─────────────────────────────────────────────────────────
    # Main area
    # ─────────────────────────────────────────────────────────
    def _build_main(self):
        main = ctk.CTkFrame(self, fg_color=BG_DEEP)
        main.grid(row=0, column=1, sticky="nsew", padx=(1, 0))
        main.grid_columnconfigure((0, 1, 2, 3), weight=1)
        main.grid_rowconfigure(1, weight=1)

        # ── KPI Cards
        kpi_config = [
            ("CONFIRMED",  ACCENT_CYAN,  "Total Cases"),
            ("DEATHS",     DANGER_RED,   "Total Deaths"),
            ("RECOVERED",  SUCCESS_GRN,  "Total Recovered"),
            ("MORTALITY",  ACCENT_GOLD,  "Mortality Rate"),
        ]
        self.kpi_labels = {}

        for col, (key, color, title) in enumerate(kpi_config):
            card = ctk.CTkFrame(main, fg_color=BG_CARD,
                                corner_radius=8,
                                border_width=1, border_color=BORDER)
            card.grid(row=0, column=col, padx=(12 if col == 0 else 6, 6 if col < 3 else 12),
                      pady=(14, 8), sticky="ew")

            # top accent stripe
            stripe = ctk.CTkFrame(card, height=3, fg_color=color, corner_radius=0)
            stripe.pack(fill="x", side="top")

            ctk.CTkLabel(card, text=key,
                         font=ctk.CTkFont(family="Courier New", size=9),
                         text_color=TEXT_SEC).pack(pady=(8, 0))
            val = ctk.CTkLabel(card, text="—",
                               font=ctk.CTkFont(family="Courier New", size=22, weight="bold"),
                               text_color=color)
            val.pack(pady=(2, 2))
            ctk.CTkLabel(card, text=title,
                         font=ctk.CTkFont(family="Courier New", size=9),
                         text_color=TEXT_SEC).pack(pady=(0, 8))
            self.kpi_labels[title] = val

        # ── Chart canvas
        chart_outer = ctk.CTkFrame(main, fg_color=BG_CARD,
                                   corner_radius=10,
                                   border_width=1, border_color=BORDER)
        chart_outer.grid(row=1, column=0, columnspan=4,
                         padx=12, pady=(0, 6), sticky="nsew")
        chart_outer.grid_rowconfigure(0, weight=1)
        chart_outer.grid_columnconfigure(0, weight=1)

        self.fig = plt.Figure(figsize=(10, 5.8), facecolor=BG_CARD)
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_outer)
        self.canvas.get_tk_widget().configure(bg=BG_CARD, highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=2, pady=2)

        # ── Table
        table_frame = ctk.CTkFrame(main, fg_color=BG_PANEL,
                                   corner_radius=8,
                                   border_width=1, border_color=BORDER)
        table_frame.grid(row=2, column=0, columnspan=4,
                         padx=12, pady=(0, 12), sticky="ew")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.Treeview",
                         background=BG_PANEL,
                         foreground=TEXT_PRI,
                         rowheight=26,
                         fieldbackground=BG_PANEL,
                         bordercolor=BORDER,
                         relief="flat",
                         font=("Courier New", 10))
        style.configure("Dark.Treeview.Heading",
                         background=BG_ELEVATED,
                         foreground=ACCENT_CYAN,
                         font=("Courier New", 10, "bold"),
                         relief="flat",
                         borderwidth=0)
        style.map("Dark.Treeview",
                  background=[("selected", BG_ELEVATED)],
                  foreground=[("selected", ACCENT_CYAN)])

        self.table = ttk.Treeview(
            table_frame,
            columns=("Rank", "Country", "Confirmed", "Deaths", "Recovered"),
            show="headings", height=5, style="Dark.Treeview",
        )
        col_widths = {"Rank": 50, "Country": 180, "Confirmed": 130,
                      "Deaths": 110, "Recovered": 130}
        for col in self.table["columns"]:
            self.table.heading(col, text=col.upper())
            self.table.column(col, anchor="center", width=col_widths.get(col, 100))

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical",
                                   command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scrollbar.pack(side="right", fill="y")

    # ─────────────────────────────────────────────────────────
    # Status bar
    # ─────────────────────────────────────────────────────────
    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, height=26, corner_radius=0,
                           fg_color=BG_PANEL,
                           border_width=1, border_color=BORDER)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_propagate(False)

        self.status_var = ctk.StringVar(value="READY  ·  No dataset loaded")
        ctk.CTkLabel(bar, textvariable=self.status_var,
                     font=ctk.CTkFont(family="Courier New", size=10),
                     text_color=TEXT_SEC,
                     anchor="w").pack(side="left", padx=14)

        ctk.CTkLabel(bar, text="COVID-19 Dashboard v2.0",
                     font=ctk.CTkFont(family="Courier New", size=10),
                     text_color=TEXT_SEC).pack(side="right", padx=14)

    # ─────────────────────────────────────────────────────────
    # Data logic
    # ─────────────────────────────────────────────────────────
    def load_data(self):
        try:
            try:
                self.df = pd.read_csv(DEFAULT_FILE_PATH)
            except Exception:
                self.df = pd.read_csv(DEFAULT_FILE_PATH, sep="\t")

            if not REQUIRED_COLUMNS.issubset(self.df.columns):
                raise ValueError(f"Dataset must contain: {REQUIRED_COLUMNS}")

            self.df["Date"] = pd.to_datetime(self.df["Date"])
            for col in ["Confirmed", "Deaths", "Recovered"]:
                self.df[col] = pd.to_numeric(self.df[col], errors="coerce").fillna(0)

            self.df["Active"]    = self.df["Confirmed"] - self.df["Deaths"] - self.df["Recovered"]
            self.df["New_Cases"] = self.df.groupby("Country")["Confirmed"].diff().fillna(0)

            self.latest_data = self.df.sort_values("Date").groupby("Country").tail(1).copy()
            self.latest_data["Mortality_Rate"] = (
                self.latest_data["Deaths"] / self.latest_data["Confirmed"] * 100
            ).fillna(0)

            countries = ["All"] + sorted(self.df["Country"].dropna().unique().tolist())
            self.country_dropdown.configure(values=countries)

            self.refresh_dashboard()
            self.status_var.set(f"ONLINE  ·  {len(self.df):,} records · {self.df['Country'].nunique()} countries")

        except Exception as e:
            messagebox.showerror("Load Error", f"Failed to load dataset:\n{e}")
            self.status_var.set(f"ERROR  ·  {e}")

    def refresh_dashboard(self):
        data = self.get_filtered_data()
        if data is None or data.empty:
            return
        latest = (data.sort_values("Date").tail(1)
                  if self.country_var.get() != "All"
                  else self.latest_data)

        tc = latest["Confirmed"].sum()
        td = latest["Deaths"].sum()
        tr = latest["Recovered"].sum()
        mt = (td / tc * 100) if tc > 0 else 0

        self.kpi_labels["Total Cases"].configure(text=f"{int(tc):,}")
        self.kpi_labels["Total Deaths"].configure(text=f"{int(td):,}")
        self.kpi_labels["Total Recovered"].configure(text=f"{int(tr):,}")
        self.kpi_labels["Mortality Rate"].configure(text=f"{mt:.2f}%")

        self._update_table()
        self.plot_global_trend()

    def get_filtered_data(self):
        if self.df is None:
            return None
        c = self.country_var.get()
        return self.df if c == "All" else self.df[self.df["Country"] == c]

    def search_country(self):
        q = self.search_var.get().strip().lower()
        vals = self.country_dropdown.cget("values")
        hits = [c for c in vals if q in c.lower()]
        if hits:
            self.country_var.set(hits[0])
            self.refresh_dashboard()
        else:
            messagebox.showinfo("Not Found", f"No country matching '{q}'.")

    def _update_table(self):
        for row in self.table.get_children():
            self.table.delete(row)
        top = self.latest_data.sort_values("Confirmed", ascending=False).head(10)
        for rank, (_, row) in enumerate(top.iterrows(), 1):
            self.table.insert("", "end", values=(
                f"#{rank}",
                row["Country"],
                f"{int(row['Confirmed']):,}",
                f"{int(row['Deaths']):,}",
                f"{int(row['Recovered']):,}",
            ))

    # ─────────────────────────────────────────────────────────
    # Chart helpers
    # ─────────────────────────────────────────────────────────
    def _ax(self):
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        ax.set_facecolor(BG_ELEVATED)
        return ax

    def _finalize(self, ax, title):
        ax.set_title(title, color=TEXT_PRI, fontsize=13,
                     fontfamily="monospace", fontweight="bold", pad=14)
        for spine in ax.spines.values():
            spine.set_edgecolor(BORDER)
        ax.tick_params(colors=TEXT_SEC, labelsize=9)
        ax.xaxis.label.set_color(TEXT_SEC)
        ax.yaxis.label.set_color(TEXT_SEC)
        self.fig.tight_layout(pad=1.6)
        self.canvas.draw_idle()

    # ─────────────────────────────────────────────────────────
    # Plot functions
    # ─────────────────────────────────────────────────────────
    def plot_global_trend(self):
        data = self.get_filtered_data()
        ax = self._ax()
        trend = data.groupby("Date")["Confirmed"].sum()
        ax.fill_between(trend.index, trend.values,
                        color=ACCENT_CYAN, alpha=0.12)
        ax.plot(trend.index, trend.values,
                color=ACCENT_CYAN, linewidth=2.2, zorder=3)
        ax.set_xlabel("Date")
        ax.set_ylabel("Confirmed Cases")
        self._finalize(ax, f"INFECTION TREND  ·  {self.country_var.get().upper()}")

    def plot_choropleth(self):
        if self.df is None or self.df.empty:
            messagebox.showwarning("No Data", "Please load a dataset first.")
            return
        try:
            self.status_var.set("LOADING MAP…")
            ax = self._ax()
            try:
                if geodatasets:
                    world = gpd.read_file(geodatasets.get_path("naturalearth.lowres"))
                else:
                    raise ImportError
            except Exception:
                try:
                    world = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
                except Exception:
                    url = "https://naturalearth.s3.amazonaws.com/110m_cultural/ne_110m_admin_0_countries.zip"
                    world = gpd.read_file(url)

            map_data = self.latest_data.copy()
            name_fix = {
                "USA": "United States of America", "US": "United States of America",
                "United States": "United States of America", "UK": "United Kingdom",
                "UAE": "United Arab Emirates", "Korea, South": "South Korea",
                "Congo (Kinshasa)": "Dem. Rep. Congo", "Congo (Brazzaville)": "Congo",
            }
            map_data["Country"] = map_data["Country"].replace(name_fix)
            map_col = next((c for c in ["name", "NAME", "name_long"] if c in world.columns), world.columns[0])
            merged = world.merge(map_data, left_on=map_col, right_on="Country", how="left")
            vmax = merged["Confirmed"].max() or 1

            merged.plot(
                column="Confirmed", cmap="YlOrRd",
                linewidth=0.25, edgecolor="#0D1A2A",
                legend=True, norm=LogNorm(vmin=1, vmax=vmax),
                missing_kwds={"color": BG_ELEVATED, "label": "No Data"},
                legend_kwds={"label": "Confirmed Cases (log)", "shrink": 0.55,
                             "labelcolor": TEXT_PRI},
                ax=ax,
            )
            ax.set_facecolor(BG_DEEP)
            ax.set_axis_off()
            self._finalize(ax, "GLOBAL CASE DISTRIBUTION")
            self.status_var.set("MAP LOADED")
        except Exception as e:
            messagebox.showerror("Map Error", str(e))
            self.status_var.set(f"MAP ERROR  ·  {e}")

    def plot_top_countries(self):
        ax = self._ax()
        top = self.latest_data.sort_values("Confirmed", ascending=False).head(10)
        colors = [ACCENT_CYAN] + [BORDER] * 9
        bars = ax.barh(top["Country"][::-1],
                       top["Confirmed"][::-1],
                       color=colors[::-1],
                       edgecolor="none", height=0.65)
        # value labels
        for bar in bars:
            w = bar.get_width()
            ax.text(w * 1.01, bar.get_y() + bar.get_height() / 2,
                    f"{int(w):,}", va="center", ha="left",
                    fontsize=8, color=TEXT_SEC, fontfamily="monospace")
        ax.set_xlabel("Confirmed Cases")
        self._finalize(ax, "TOP 10 COUNTRIES BY CONFIRMED CASES")

    def plot_mortality_rate(self):
        ax = self._ax()
        top = (self.latest_data[self.latest_data["Confirmed"] > 1000]
               .sort_values("Mortality_Rate", ascending=False).head(10))
        cmap_vals = [DANGER_RED if i == 0 else ACCENT_GOLD if i < 3 else BORDER
                     for i in range(len(top))]
        ax.barh(top["Country"][::-1],
                top["Mortality_Rate"][::-1],
                color=cmap_vals[::-1],
                edgecolor="none", height=0.65)
        ax.set_xlabel("Mortality Rate (%)")
        self._finalize(ax, "MORTALITY RATE  ·  COUNTRIES > 1K CASES")

    def plot_new_cases(self):
        data = self.get_filtered_data()
        ax = self._ax()
        daily = data.groupby("Date")["New_Cases"].sum()
        ax.fill_between(daily.index, daily.values,
                        color=ACCENT_GOLD, alpha=0.18)
        ax.bar(daily.index, daily.values,
               color=ACCENT_GOLD, alpha=0.75,
               width=1.5, edgecolor="none")
        ax.set_xlabel("Date")
        ax.set_ylabel("New Cases")
        self._finalize(ax, f"DAILY NEW CASES  ·  {self.country_var.get().upper()}")

    def plot_heatmap(self):
        ax = self._ax()
        corr = self.df[["Confirmed", "Deaths", "Recovered", "Active"]].corr()
        sns.heatmap(corr, annot=True, fmt=".2f",
                    cmap="mako",
                    annot_kws={"size": 11, "color": TEXT_PRI,
                               "family": "monospace"},
                    linewidths=1, linecolor=BORDER,
                    square=True, ax=ax,
                    cbar_kws={"shrink": 0.8})
        ax.tick_params(colors=TEXT_PRI, labelsize=10)
        self._finalize(ax, "METRIC CORRELATION HEATMAP")

    def plot_scatter(self):
        ax = self._ax()
        data = self.latest_data.copy()
        sizes = (data["Mortality_Rate"] / data["Mortality_Rate"].max() * 300).clip(10)
        scatter = ax.scatter(data["Confirmed"], data["Deaths"],
                             s=sizes, c=data["Mortality_Rate"],
                             cmap="plasma",
                             alpha=0.75, edgecolors=BORDER,
                             linewidths=0.4, zorder=3)
        cbar = self.fig.colorbar(scatter, ax=ax, shrink=0.7)
        cbar.set_label("Mortality Rate (%)", color=TEXT_SEC, fontsize=9)
        cbar.ax.yaxis.set_tick_params(color=TEXT_SEC, labelsize=8)
        plt.setp(cbar.ax.yaxis.get_ticklabels(), color=TEXT_SEC)
        ax.set_xlabel("Confirmed Cases")
        ax.set_ylabel("Deaths")
        self._finalize(ax, "CONFIRMED CASES  ·  VS  ·  DEATHS")

    def plot_multi_country(self):
        ax = self._ax()
        top5 = (self.latest_data.sort_values("Confirmed", ascending=False)
                .head(5)["Country"].tolist())
        palette = [ACCENT_CYAN, DANGER_RED, ACCENT_GOLD, SUCCESS_GRN, "#C77DFF"]
        for i, country in enumerate(top5):
            sub = self.df[self.df["Country"] == country]
            ax.plot(sub["Date"], sub["Confirmed"],
                    label=country, color=palette[i],
                    linewidth=1.8, alpha=0.9)
        ax.legend(framealpha=0.15)
        ax.set_xlabel("Date")
        ax.set_ylabel("Confirmed Cases")
        self._finalize(ax, "TOP 5 COUNTRIES  ·  GROWTH COMPARISON")

    def plot_stacked_area(self):
        ax = self._ax()
        temp = self.df.groupby("Date")[["Deaths", "Recovered", "Active"]].sum()
        ax.stackplot(temp.index,
                     temp["Deaths"], temp["Recovered"], temp["Active"],
                     labels=["Deaths", "Recovered", "Active"],
                     colors=[DANGER_RED, SUCCESS_GRN, ACCENT_CYAN],
                     alpha=0.72)
        ax.legend(loc="upper left", framealpha=0.15)
        ax.set_xlabel("Date")
        self._finalize(ax, "GLOBAL CASE COMPOSITION  ·  OVER TIME")

    # ─────────────────────────────────────────────────────────
    # Export / save
    # ─────────────────────────────────────────────────────────
    def save_chart(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")],
            title="Save Chart As…",
        )
        if path:
            self.fig.savefig(path, facecolor=BG_CARD, dpi=150)
            messagebox.showinfo("Saved", f"Chart saved to:\n{path}")

    def export_summary(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV File", "*.csv"), ("All Files", "*.*")],
            title="Export Summary CSV…",
        )
        if path:
            self.latest_data.to_csv(path, index=False)
            messagebox.showinfo("Exported", f"Summary exported to:\n{path}")


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = CovidDashboard()
    app.mainloop()
