"""Build the RailWatch railway-damage catalogue (CSV + GeoJSON).

Every coordinate below comes from a cited source or from a documented
derivation (see coord_quality / coord_note). Nothing is guessed silently:
records without a defensible position keep lat/lon empty.

Usage: python build_catalog.py OUT_DIR
"""
import csv
import json
import sys
from pathlib import Path

from geer_points import parse_appx, parse_obs

EQ_TR_A = ("2023 Kahramanmaraş Mw7.8 (Pazarcık)", "2023-02-06T01:17:34Z")
EQ_TR_B = ("2023 Kahramanmaraş Mw7.5 (Elbistan)", "2023-02-06T10:24:00Z")
EQ_HR = ("2020 Petrinja Mw6.4", "2020-12-29T11:19:54Z")
EQ_TR_SEQ = ("2023 Kahramanmaraş sequence (incl. Mw6.3 Hatay 2023-02-20)", "2023-02-06T01:17:34Z")
EVENTS = {"A": EQ_TR_A, "B": EQ_TR_B, "SEQ": EQ_TR_SEQ}

S = {
    "ITU": "https://haberler.itu.edu.tr/docs/default-source/default-document-library/2023_itu_subat_2023_deprem_son_raporu.pdf",
    "GEER_VR": "https://www.geerassociation.org/components/com_geer_reports/geerfiles/GEER%202023%20Turkey%20EQ%20Virtual%20Report.pdf",
    "GEER_FULL": "https://geerassociation.org/components/com_geer_reports/geerfiles/GEER_2023_Turkey_Earthquake_FullReport_ReducedSize.pdf",
    "GEER_P3": "https://geerassociation.org/components/com_geer_reports/geerfiles/Phase%203%20Turkiye%20Earthquake%20Report_v3.pdf",
    "MOSS25": "https://journals.sagepub.com/doi/10.1177/87552930241281007",
    "ZABCI_TWEET": "https://twitter.com/CengizZabci/status/1623236454926229504/photo/1",
    "AYDAN": "https://link.springer.com/article/10.1186/s40677-024-00299-0",
    "YAN": "https://geoenvironmental-disasters.springeropen.com/articles/10.1186/s40677-024-00272-x",
    "T3_REDESIGN": "https://link.springer.com/article/10.1007/s10064-025-04217-y",
    "TUNNELS_RG": "https://www.researchgate.net/publication/371349020_Seismic_Performance_of_Transportation_Tunnels_in_the_Region_Affected_by_the_6_February_2023_Turkiye_Earthquake_Sequence_A_General_Assessment",
    "METU": "https://avesis.tedu.edu.tr/yayin/06737146-9296-4ee9-9e8b-e47459a89d04/preliminary-reconnaissance-report-on-february-6-2023-kahramanmaras-pazarcik-mw-7-7-and-elbistan-mw-7-6-earthquakes/document.pdf",
    "JICA": "https://openjicareport.jica.go.jp/pdf/12390621.pdf",
    "DAILYSABAH": "https://www.dailysabah.com/turkey/roads-railways-walls-fields-moved-by-turkiye-quake-report/news",
    "RISKFRONTIERS": "https://riskfrontiers.com/insights/turkey-earthquakes-cause-surface-faulting-2023/",
    "RAILLYNEWS": "https://www.raillynews.com/2023/02/train-tracks-became-like-this-after-the-earthquake/",
    "RG_MATERIALS": "https://www.researchgate.net/publication/376246273_Materials_and_Structural_Failures_Observed_after_the_February_6_2023_Kahramanmaras_Earthquake_in_Turkey",
    "WIKI_NARLI": "https://en.wikipedia.org/wiki/Narl%C4%B1,_Pazarc%C4%B1k",
    "WIKI_OZAN": "https://en.wikipedia.org/wiki/Ozan,_G%C3%B6lba%C5%9F%C4%B1",
    "WIKI_ISLAHIYE_ST": "https://en.wikipedia.org/wiki/%C4%B0slahiye_railway_station",
    "WAYMARK_FEVZIPASA": "https://www.waymarking.com/waymarks/WMC9YB_Fevzipasa_Railway_Station_Fevzipasa_Tren_Istasyonu_Gaziantep_Province_Turkey",
    "ESEHIR_GOLBASI_ST": "https://www.e-sehir.com/turkiye-haritasi/golbasi-istasyonu-adiyaman-nerede-nasil-gidilir.html",
    "HZI": "https://www.hzinfra.hr/ministar-butkovic-obisao-potresom-pogodeni-kolodvor-sisak/",
    "IFRC": "https://reliefweb.int/report/croatia/croatia-petrinja-earthquake-response-final-report-mdrhr004",
    "NAROD": "https://narod.hr/hrvatska/milijunsku-stetu-od-potresa-biljeze-i-drzavne-tvrtke-hep-hrvatske-ceste-hz",
    "GETBYBUS_SISAK": "https://getbybus.com/en-gb/travel-sisak",
}

CROSSING_NOTE = ("Перетин колії Natural Earth 10m з активним розломом GEM (не з лінією розриву 2023); "
                 "уточнити refine_coords.py з USGS surface_rupture_lines + OSM")

# coord_quality -> typical horizontal uncertainty, metres
UNCERT = {"exact_published": 50, "station": 300, "crossing_estimate": 1500,
          "settlement": 2500, "segment": None, "unknown": None}


def rec(**kw):
    kw.setdefault("lat", None)
    kw.setdefault("lon", None)
    kw.setdefault("chainage_km", None)
    kw.setdefault("observed_date", None)
    kw.setdefault("photo_refs", [])
    kw.setdefault("coord_note", "")
    kw.setdefault("line_coords", None)
    kw.setdefault("lang", "uk")
    kw["coord_uncertainty_m"] = UNCERT[kw["coord_quality"]]
    return kw


RECORDS = [
    rec(id="TR-01", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Шекероба (Şekeroba), схід",
        lat=37.270450, lon=36.783522, coord_quality="exact_published",
        coord_note="ITU: 37°16'13.62\"N 36°47'0.678\"E, 540 м; перетин NE×GEM за 0,8 км — збігається",
        label="damage", damage_type="track_offset_buckling",
        cause="surface_fault_rupture",
        description="Лівосторонній зсув рейок там, де поверхневий розрив Східноанатолійського розлому перетнув колію; buckling.",
        observed_date="2023-02-08",
        photo_refs=["ITU, Şekil 1.13, с. 19", "GEER Virtual Report, Fig. 24–25",
                    "Фото C. Zabcı, 2023-02-08: " + S["ZABCI_TWEET"]],
        sources=[S["ITU"], S["GEER_VR"], S["AYDAN"]]),

    rec(id="TR-02", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Нарли (Narlı), лінія Нарли",
        lat=37.39250, lon=37.14222, coord_quality="settlement",
        coord_note="Центр Нарли (Wikipedia); точне місце зсуву колії не опубліковане",
        label="damage", damage_type="track_offset_buckling;embankment_slope_instability",
        cause="surface_fault_rupture",
        description="Зсув колії на 2,7 м ліворуч (MTA); тріщини й buckling рейок; нестійкість укосу залізничного насипу. Розрив сегмента Нарли.",
        observed_date="2023-02-10/2023-02-14",
        photo_refs=["METU, Fig. 8.2–8.4", "Riskfrontiers, Fig. 8 (фото H. S. Akyüz)"],
        sources=[S["DAILYSABAH"], S["METU"], S["RISKFRONTIERS"], S["AYDAN"], S["WIKI_NARLI"]]),

    rec(id="TR-03", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Тюркоглу (Türkoğlu), південь — перетин розлому",
        lat=37.3489, lon=36.8284, coord_quality="crossing_estimate",
        coord_note=CROSSING_NOTE + "; GEER: розрив перетинає дорогу на 37.3706, 36.8692 (G45-04) — фактичний перетин з колією може бути ближче до неї",
        label="damage", damage_type="track_buckling",
        cause="surface_fault_rupture",
        description="Рейки зігнуті на лінії розлому між Тюркоглу та Іслахіє; buckling колії біля Тюркоглу (розрив під кутом 30–85° до колії, S-подібна форма).",
        photo_refs=["Raillynews (фото, лютий 2023)", "Materials & Structural Failures…, Fig. 22a–b"],
        sources=[S["AYDAN"], S["RAILLYNEWS"], S["RG_MATERIALS"]]),

    rec(id="TR-04", asset_type="railway_bridge", country="TR", event=EQ_TR_A, site_name="Тюркоглу — ферменний залізничний міст",
        lat=37.3489, lon=36.8284, coord_quality="crossing_estimate",
        coord_note="Міст за 60–150 м від розриву біля Тюркоглу; позиція = найближчий перетин (оцінка)",
        label="damage", damage_type="bridge_span_displaced",
        cause="strong_shaking;permanent_ground_strain",
        description="Ферменний міст зсунувся з опорних подушок; за автором — високі прискорення й залишкова деформація ґрунту.",
        photo_refs=["Aydan 2024, Fig. 17"], sources=[S["AYDAN"]]),

    rec(id="TR-05", asset_type="railway_yard", country="TR", event=EQ_TR_A, site_name="Türkoğlu Lojistik Merkezi (вантажний залізничний термінал)",
        lat=37.372, lon=36.861, coord_quality="exact_published",
        label="damage", damage_type="yard_pavement_cracks_ejecta",
        cause="liquefaction_probable",
        description="Тріщини в покритті завдовжки кілька метрів, гравійно-піщані викиди біля тріщин і швів — майданчик навантаження поїздів. Причина в звіті не названа; викиди вказують на розрідження.",
        observed_date="2023-03-04",
        photo_refs=["GEER-EERI 2023, Fig. 4.65"], sources=[S["GEER_FULL"]]),

    rec(id="TR-06", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Станція Гьольбаши (Gölbaşı) і колія в бік Малатьї",
        lat=37.78889, lon=37.63500, coord_quality="station",
        coord_note="Координати станції 37°47'20\"N 37°38'06\"E; пошкоджена ділянка — на схід від станції (бік Малатьї)",
        label="damage", damage_type="track_buckling;rail_joint_separation;roadbed_subsidence;derailment",
        cause="lateral_spreading_liquefaction;fault_splay",
        description="Перекинуті вагони, розійшлися стики рейок, бічний вигин рейок (ITU). Просідання полотна й баласту через бічне розтікання при розрідженні (JICA); розгалуження розлому + розрідження (Aydan). Полотно замінено бетонним, січень 2025.",
        photo_refs=["ITU, Resim 21–23 (~с. 154)", "JICA, розд. 6"],
        sources=[S["ITU"], S["JICA"], S["AYDAN"], S["ESEHIR_GOLBASI_ST"]]),

    rec(id="TR-07", asset_type="ground", country="TR", event=EQ_TR_A, site_name="Гьольбаши — бічне розтікання на півдні озера",
        lat=37.7939, lon=37.6494, coord_quality="exact_published",
        coord_note="Опорні координати фото дрона (Moss et al. 2025); чи зачіпає колію — перевірити на OSM",
        label="ground_failure_near_rail", damage_type="lateral_spreading",
        cause="liquefaction",
        description="Бічне розтікання ґрунту на південному березі озера Гьольбаши; ймовірно та сама зона, що пошкодила колію за JICA. Корисно як мітка деформації ґрунту для InSAR.",
        observed_date="2023-03-30",
        photo_refs=["Moss et al. 2025, Fig. 14–15", "GEER Phase 3, Fig. 2.6"],
        sources=[S["MOSS25"], S["GEER_P3"]]),

    rec(id="TR-08", asset_type="railway_tunnel", country="TR", event=EQ_TR_A, site_name="Тунель T3 біля с. Озан (лінія Малатья–Нарли)",
        lat=37.8216, lon=37.6770, coord_quality="crossing_estimate",
        coord_note=CROSSING_NOTE + "; с. Озан за Wikipedia 37.820, 37.678",
        chainage_km=142.721,
        label="damage", damage_type="tunnel_collapse;track_uplift;portal_landslide",
        cause="surface_fault_rupture",
        description="Сегмент Еркенек перетнув тунель (680 м, 1933 р.) на км 142+721 під кутом ~80°: зсув ~2,8 м ліворуч і до 28 см по вертикалі; ~48 м обвалу в межах 145 м деформованої ділянки; рейки підняті ~1 м біля виходу; зсув на вихідному порталі закрив лінію.",
        photo_refs=["Re-design of a railway tunnel… 2025, Fig. 3b–d, 4b", "Yan et al. 2024, Fig. 4"],
        sources=[S["T3_REDESIGN"], S["YAN"], S["AYDAN"], S["TUNNELS_RG"], S["WIKI_OZAN"]]),

    rec(id="TR-09", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Февзіпаша (Fevzipaşa) — станція, схили, колія",
        lat=37.1032, lon=36.6464, coord_quality="exact_published",
        coord_note="GEER-EERI, Appendix A, Site 50; станція за 0,6 км: 37.09883, 36.63862",
        label="damage", damage_type="rockfall_on_track;slope_failure;retaining_wall_failure;derailment",
        cause="rockfall_landslide_shaking",
        description="Каменепад на колію біля станції (MTA); обвал південного схилу й підпірної стінки, сход рухомого складу (JICA). Site 50: «rockfalls and spreads, walls, train tracks», PGA ≈ 1,35 g.",
        photo_refs=["JICA, розд. 6", "METU, Fig. 8.9 (дороги поруч)"],
        sources=[S["GEER_FULL"], S["JICA"], S["DAILYSABAH"], S["WAYMARK_FEVZIPASA"]]),

    rec(id="TR-10", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Біля Іслахіє — колія на сегменті Аманос",
        lat=37.0438, lon=36.6247, coord_quality="crossing_estimate", coord_note=CROSSING_NOTE,
        label="damage", damage_type="track_displacement",
        cause="surface_fault_rupture",
        description="Зміщена колія біля Іслахіє вздовж розірваного сегмента Аманос (METU). Ділянка Іслахіє–Февзіпаша (9 км) була закрита, рух відновлено в листопаді 2024.",
        sources=[S["METU"], S["JICA"]]),

    rec(id="TR-11", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Февзіпаша–Іслахіє, 3 км виїмок",
        coord_quality="segment",
        coord_note="Точний 3-км відрізок невідомий; геометрія = відрізок між станціями Іслахіє і Февзіпаша (~8 км)",
        line_coords=[[36.63639, 37.03056], [36.63862, 37.09883]],
        label="damage", damage_type="cut_slope_collapse;embankment_slide;rockfall",
        cause="rockfall_landslide_shaking",
        description="Обвал схилів у вапнякових виїмках, зсуви насипу, каменепад; колію знімали.",
        photo_refs=["JICA, розд. 6"], sources=[S["JICA"], S["WIKI_ISLAHIYE_ST"], S["WAYMARK_FEVZIPASA"]]),

    rec(id="TR-12", asset_type="railway_bridge", country="TR", event=EQ_TR_A, site_name="Міст Alman (лінія Гьольбаши–Малатья)",
        coord_quality="unknown", chainage_km=145.0,
        coord_note="Пікет оцінено: укриття від каменепаду ~км 160 лежить ~15 км від мосту в бік Малатьї (JICA)",
        label="damage", damage_type="bridge_pier_cracking",
        cause="strong_shaking",
        description="Тріщини й сколи неармованих опор арочного залізобетонного мосту; відремонтовано обоймами, липень 2023.",
        photo_refs=["JICA, розд. 6"], sources=[S["JICA"]]),

    rec(id="TR-13", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Пагорб Ататан — каменепад на колію",
        coord_quality="unknown", label="damage", damage_type="rockfall_on_track",
        cause="rockfall", description="Каменепад досяг колії.",
        photo_refs=["Aydan 2024, Fig. 26"], sources=[S["AYDAN"]]),

    rec(id="TR-14", asset_type="railway_bridge", country="TR", event=EQ_TR_A, site_name="Варто Мезраси — ферменний міст",
        coord_quality="unknown", label="damage", damage_type="bridge_span_displaced",
        cause="strong_shaking;permanent_ground_strain",
        description="Ферменний міст зсунувся з опор, 60–150 м від розриву.",
        photo_refs=["Aydan 2024, Fig. 17"], sources=[S["AYDAN"]]),

    rec(id="TR-15", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Кандидат: перетин сегмента Пазарджик з колією",
        lat=37.6836, lon=37.4897, coord_quality="crossing_estimate", coord_note=CROSSING_NOTE,
        label="candidate", damage_type="", cause="surface_fault_rupture",
        description="Перетин колії з розломом без задокументованого пошкодження. Ділянка Пазарджик–Малатья (164 км) була закрита.",
        sources=[S["JICA"]]),

    rec(id="TR-16", asset_type="railway", country="TR", event=EQ_TR_A, site_name="Кандидат: Февзіпаша–Нурдаг, перетин сегмента Аманос",
        lat=37.1402, lon=36.6828, coord_quality="crossing_estimate", coord_note=CROSSING_NOTE,
        label="candidate", damage_type="", cause="surface_fault_rupture",
        description="Перетин колії з розломом; ділянка Февзіпаша–Нурдаг (14 км) була закрита. Конкретного опису пошкодження немає.",
        sources=[S["JICA"]]),

    rec(id="TR-N01", asset_type="railway_bridge", country="TR", event=EQ_TR_A, site_name="Нарли, станція KHMN — залізничний міст і насип",
        lat=37.3916, lon=37.1574, coord_quality="exact_published",
        label="no_damage", damage_type="minor_retaining_wall_damage",
        cause="strong_shaking",
        description="Залізничний міст і насип біля підніжжя пагорба «performed well»; незначне пошкодження підпірної стінки з західного боку. ~5 км від траси розлому — корисний негатив.",
        observed_date="2023-03-01",
        photo_refs=["GEER-EERI 2023, Table 3.6"], sources=[S["GEER_FULL"]]),

    rec(id="TR-N02", asset_type="railway_tunnel", country="TR", event=EQ_TR_A, site_name="Тунелі Бахче–Нурдаг (будувалися)",
        lat=37.16989, lon=36.70806, coord_quality="exact_published",
        label="no_damage", damage_type="minor_portal_rockfall",
        cause="strong_shaking",
        description="Пошкоджень порталів і сегментів немає, лише каменепад біля порталу Нурдаг. Лінія на момент події будувалася — не експлуатаційна колія.",
        photo_refs=["METU, Fig. 4.8, 6.10"], sources=[S["METU"]]),

    rec(id="HR-01", asset_type="railway_station", country="HR", event=EQ_HR, site_name="Вокзал Сісак",
        lat=45.491535, lon=16.373251, coord_quality="station",
        coord_note="Координати автостанції, що стоїть поруч із вокзалом",
        label="damage", damage_type="station_building_damage",
        cause="strong_shaking",
        description="Тяжкі пошкодження будівлі вокзалу (пам'ятка культури); колія Загреб–Сісак не пошкоджена, поїзди продовжували зупинятися.",
        observed_date="2021-01-05",
        photo_refs=["HŽ Infrastruktura, 5.01.2021"], sources=[S["HZI"], S["IFRC"], S["GETBYBUS_SISAK"]]),

    rec(id="HR-02", asset_type="railway_bridge", country="HR", event=EQ_HR, site_name="Міст через Купу (Сісак–Сісак Капраг); станції Лекенік і Греда",
        coord_quality="unknown", label="damage_unverified", damage_type="bridge_damage;station_damage",
        cause="strong_shaking",
        description="Повідомлення про пошкодження мосту й двох станцій, лінію тимчасово закрито. Джерело — лише пошуковий уривок; IFRC пише, що інших пошкоджень, крім вокзалу Сісак, немає.",
        sources=[S["NAROD"], S["IFRC"]]),
]


def to_feature(r):
    if r["line_coords"]:
        geom = {"type": "LineString", "coordinates": r["line_coords"]}
    elif r["lat"] is not None:
        geom = {"type": "Point", "coordinates": [r["lon"], r["lat"]]}
    else:
        geom = None
    props = {k: v for k, v in r.items() if k not in ("line_coords", "event")}
    props["event_name"], props["event_time_utc"] = r["event"]
    props["photo_refs"] = " | ".join(r["photo_refs"])
    props["sources"] = " | ".join(r["sources"])
    return {"type": "Feature", "geometry": geom, "properties": props}


COLS = ["id", "country", "asset_type", "label", "cause", "damage_type", "event_name", "event_time_utc",
        "site_name", "lat", "lon", "coord_quality", "coord_uncertainty_m", "coord_note", "chainage_km",
        "description", "lang", "observed_date", "photo_refs", "sources"]


def geer_records():
    out = []
    for r in parse_obs() + parse_appx():
        fig = r["figure"]
        out.append(rec(id=r["ref"], asset_type=r["asset"], country="TR", event=EVENTS[r["event"]],
                       site_name=r["place"], lat=r["lat"], lon=r["lon"], coord_quality="exact_published",
                       coord_note=r["note"], label=r["label"], damage_type="", cause=r["cause"],
                       description=r["description"], observed_date=r["observed"], lang="en",
                       photo_refs=[f"GEER-EERI 2023, {fig}"] if fig.startswith("Fig") else [],
                       sources=[S["GEER_FULL"]] + ([S["MOSS25"]] if "Moss" in fig else [])))
    return out


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    recs = RECORDS + geer_records()
    ids = [r["id"] for r in recs]
    assert len(ids) == len(set(ids)), "duplicate ids"
    feats = [to_feature(r) for r in recs]
    (out / "railwatch_damage_catalog.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    with open(out / "railwatch_damage_catalog.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for ft in feats:
            p = ft["properties"]
            w.writerow({c: ("" if p.get(c) is None else p.get(c)) for c in COLS})
    print(f"{len(feats)} records -> {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
