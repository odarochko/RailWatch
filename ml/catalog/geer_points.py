"""Observation points transcribed from the GEER-EERI 2023 report.

Source: "February 6, 2023 Türkiye Earthquakes: Report on Geoscience and Engineering
Impacts", GEER Association Report 082, doi:10.18118/G6PM34 (May 6, 2023).
PDF: https://geerassociation.org/components/com_geer_reports/geerfiles/GEER_2023_Turkey_Earthquake_FullReport_ReducedSize.pdf

Coordinates are copied as printed in the report. Known issues are flagged in `note`.
Event codes: A = Mw7.8 Pazarcık 01:17 UTC, B = Mw7.5 Elbistan 10:24 UTC,
SEQ = the sequence incl. the Mw6.3 Hatay aftershock of 2023-02-20 (cannot be separated).

Row format (pipe-separated):
ref | lat | lon | asset | label | cause | event | place | observed | description | figure | note
"""

OBS = r"""
G2-01|36.366992|36.279822|airport|ground_failure|fault_rupture|SEQ|Hatay Airport, north fence|2023-02-15|Left-stepping en echelon left-lateral rupture with down-to-east component at the airport fence|Fig. 2.7|
G2-02|37.347364|37.135503|ground|ground_failure|fault_rupture|A|Narlı fault bend||1.2 m vertical scarp; open fissures 2 m wide and 2 m deep|Sec. 2.2.2|
G2-03|37.4025|37.152778|ground|ground_failure|fault_rupture|A|Narlı plain|2023-03-01|Right-stepping en echelon rupture|Fig. 2.20A|
G2-04|37.343611|37.136944|ground|ground_failure|fault_rupture|A|Narlı, onion fields|2023-02-28|Offset furrows|Fig. 2.20B|longitude printed with "N" in source
G2-05|37.393917|37.151171|road|damage|fault_rupture|A|Farm road east of Narlı|2023-03-01|3 m left-lateral and 0.8 m vertical offset of road|Fig. 2.21A|
G2-06|37.378527|37.146124|road|damage|fault_rupture|A|Road and drainage ditch, Narlı|2023-02-28|1.5 m left-lateral offset|Fig. 2.21B|
G2-07|37.371944|37.146389|ground|ground_failure|fault_rupture|A|Narlı graben|2023-02-28|1.6 m vertical scarp; about 2 m left-lateral offset of farm ditches|Fig. 2.22A|
G2-08|37.371944|37.145556|ground|ground_failure|fault_rupture|A|Narlı graben, western boundary fault|2023-02-28|0.7 m left-lateral offset|Fig. 2.22B|
G2-09|37.391037|37.150103|ground|ground_failure|fault_rupture|A|Narlı, distributed rupture zone||About 3 m left-lateral across a 140 m wide zone|Sec. 2.2.2|
G2-10|37.120278|36.676111|ground|ground_failure|fault_rupture|A|Kozdere, range front|2023-03-05|Rupture along range front at a shutter ridge|Fig. 2.25A|
G2-11|37.127222|36.666667|building|damage|fault_rupture;shaking|A|Kozdere|2023-03-05|House collapsed on south side of shutter ridge next to the rupture|Fig. 2.25B|cause not stated in source
G2-12|37.164314|36.706504|ground|ground_failure|fault_rupture|A|South of Gökçedere|2023-03-05|Distributed rupture on bedrock hillside|Fig. 2.26|
G2-13|37.176332|36.714138|road|damage|fault_rupture|A|West of Nurdağı||Road and sidewalk displaced 3 m|Fig. 2.27A|
G2-14|37.172828|36.712396|road|damage|fault_rupture|A|West of Nurdağı||Gravel road displaced 2.8 m|Fig. 2.27B|
G2-15|37.186944|36.719444|road|damage|fault_rupture|A|West of Nurdağı|2023-03-05|Paver road and fence line offset 2.8 m left-lateral|Fig. 2.28A|
G2-16|37.186366|36.719098|road|damage|fault_rupture|A|West of Nurdağı|2023-03-05|Paver road offset 3 m left-lateral|Fig. 2.28B|
G2-17|37.480278|37.043056|road|damage|fault_rupture|A|West of Çiğli, near highway D835|2023-03-02|Gravel farm road offset 3.9 m left-lateral|Fig. 2.29A|
G2-18|37.484722|37.053889|ground|ground_failure|fault_rupture|A|West of Çiğli|2023-03-02|Drainage ditch offset 3.9 m left-lateral, 0.6 m vertical|Fig. 2.29B|
G2-19|37.491389|37.069167|road|damage|fault_rupture|A|Çiğli village|2023-03-02|Uphill-facing scarp and moletrack through the village|Fig. 2.30A|
G2-20|37.493889|37.073333|ground|ground_failure|fault_rupture|A|East side of Çiğli|2023-03-02|Right-stepping scarps and pressure ridges|Fig. 2.30B|
G2-21|37.494167|37.075556|ground|ground_failure|fault_rupture|A|East side of Çiğli|2023-03-02|Uphill-facing scarp exposing the fault plane|Fig. 2.30B inset|
G2-22|37.509167|37.123056|ground|ground_failure|fault_rupture|A|South of Kartal|2023-03-02|Moletrack 4 m wide, 1.5 m high|Fig. 2.31A|
G2-23|37.509722|37.124167|ground|ground_failure|fault_rupture|A|South of Kartal|2023-03-02|About 2 m high uphill-facing fault-plane scarp|Fig. 2.31B|
G2-24|37.509167|37.123611|ground|ground_failure|fault_rupture|A|South of Kartal, olive orchard|2023-03-02|Olive tree rows offset 4.4 m left-lateral|Fig. 2.31C|
G2-25|37.514167|37.146111|ground|ground_failure|fault_rupture|A|East of Kartal|2023-03-02|Rupture across fluvial terraces|Fig. 2.32A|
G2-26|37.512778|37.146389|ground|ground_failure|fault_rupture|A|East of Kartal|2023-03-02|Moletrack across topographic notch|Fig. 2.32B|
G2-27|37.725989|37.559038|ground|ground_failure|fault_rupture|A|West of Balkar|2023-03-03|Pressure ridge|Fig. 2.33A|
G2-28|37.726389|37.55|ground|ground_failure|fault_rupture|A|West of Balkar|2023-03-03|Moletrack, ponded water, about 1 m up-to-northwest|Fig. 2.33B|
G2-29|37.7275|37.553333|road|damage|fault_rupture|A|West of Balkar|2023-03-03|Fissures 1.5 m deep and 10 m long; tire tracks offset 2.8 m|Fig. 2.33C|
G2-30|37.817859|37.680148|ground|ground_failure|fault_rupture|A|Ozan, Gölbaşı trace near highway D360||Drainage channels and tree rows offset 1.9 m left-lateral|Sec. 2.2.3|about 0.5 km from the T3 railway tunnel estimate (TR-08)
G2-31|38.030556|37.166111|wall|damage|fault_rupture|B|Çiftlikkale|2023-03-03|Concrete wall offset 7.8 m left-lateral at stream margin|Fig. 2.35A|
G2-32|38.029722|37.168611|ground|ground_failure|fault_rupture|B|Çiftlikkale|2023-03-03|Uphill-facing scarp and fault plane on bedrock ridge|Fig. 2.35B|
G2-33|38.029444|37.161944|ground|ground_failure|fault_rupture;landslide|B|Çiftlikkale|2023-03-03|Rupture in linear valley; large landslide headscarp on hillside|Fig. 2.36|
G2-34|38.02|37.233333|power_line|damage|fault_rupture|B|Gözpınar|2023-03-04|Power poles destroyed inside an 8 m wide graben|Fig. 2.37A|
G2-35|38.02|37.233333|road|damage|fault_rupture|B|Gözpınar|2023-03-04|Dirt road offset 8.6 m inside an 8 m wide graben|Fig. 2.37A|
G2-36|38.020278|37.233333|ground|ground_failure|fault_rupture|B|Gözpınar|2023-03-04|Uphill-facing bedrock scarp|Fig. 2.37B|
G2-37|38.019130|37.241423|ground|ground_failure|fault_rupture|B|Gözpınar|2023-03-04|Graben across saddle|Fig. 2.38A|
G2-38|38.019241|37.240900|ground|ground_failure|fault_rupture|B|Gözpınar|2023-03-04|Fault plane exposed, 8.2 m left-lateral|Fig. 2.38B|
G2-39|38.015556|37.269444|ground|ground_failure|fault_rupture|B|West of Barış|2023-03-03|En echelon moletracks in a ~5 m wide zone|Fig. 2.39A|
G2-40|38.014722|37.270278|wall|damage|fault_rupture|B|West of Barış|2023-03-03|Concrete wall and fence offset 5.6 m left-lateral|Fig. 2.39B|
G2-41|38.010833|37.306944|building|no_damage|fault_rupture|B|Barış|2023-03-04|House relatively undamaged although the rupture runs along its north side|Fig. 2.40A|
G2-42|38.010556|37.3075|wall|damage|fault_rupture|B|Barış|2023-03-04|Backyard concrete wall offset 6.5 m left-lateral|Fig. 2.40B|
G2-43|38.001971|37.343925|wall|damage|fault_rupture|B|About 3 km east of Barış|2023-03-04|Rock wall at field margin offset 7.3 m left-lateral|Fig. 2.41A|
G3-01|37.3868|37.1380|building|damage|shaking|A|Strong-motion station TK 4615, Narlı|2023-03-01|Warehouse boundary wall collapsed; nearby buildings damaged|Table 3.6|
G3-03|37.4851|37.2977|building|minor_damage|shaking|A|Strong-motion station TK 4614, Pazarcık|2023-03-01|Health centre minor damage (D1); surrounding neighbourhood heavily damaged|Table 3.6|
G3-04|37.1840|36.73283|building|minor_damage|shaking;settlement|A|Strong-motion station TK 2712|2023-03-02|4-storey school: minor damage, roof shifted, stairs settled about 13 cm|Table 3.6|
G3-05|37.12852|36.67048|building|no_damage|none|A|Strong-motion station TK 2709|2023-03-02|No ground failure, no significant damage to small buildings|Table 3.6|
G3-06|37.09933|36.64837|building|damage|shaking|A|Strong-motion station TK 2708, Fevzipaşa|2023-03-02|4-storey school: noticeable damage (D2) on the east side, little on the west|Table 3.6|
G3-07|37.00777|36.6266|building|minor_damage|shaking|A|Strong-motion station TK 2718, İslahiye|2023-03-02|Religious school exterior cracking (D1–D2); no ground deformation|Table 3.6|
G3-08|36.49797|36.36612|building|minor_damage|shaking|SEQ|Strong-motion station TK 3142, Kırıkhan|2023-03-02|Minor school damage; nearby 6–8 storey buildings D2; one building uplifted about 19 cm|Table 3.6|
G3-09|36.58829|36.14839|ground|ground_failure|liquefaction|SEQ|Strong-motion station TK 3112, İskenderun|2023-03-02|Large sand boil in soccer field; water treatment tanks overflowed|Table 3.6|
G3-10|36.54634|36.16459|building|damage|shaking|SEQ|Strong-motion station TK 3115, İskenderun|2023-03-02|About 6-storey residential buildings: significant damage, still standing|Table 3.6|
G3-11|36.82763|36.20388|building|minor_damage|shaking|SEQ|Strong-motion station TK 3134, Dörtyol|2023-03-03|No visible exterior damage; interior columns of south building reportedly compromised|Table 3.6|
G3-12|36.61618|36.20661|building|no_damage|none|SEQ|Strong-motion station TK 3116|2023-03-03|No obvious damage, no ground deformation|Table 3.6|
G4-01|37.779003|37.626491|ground|ground_failure|liquefaction|A|Gölbaşı||Silty/clayey sand ejecta|Fig. 4.2|
G4-02|37.780058|37.628457|ground|ground_failure|liquefaction|A|Gölbaşı||Liquefaction-induced cracks and fractures|Fig. 4.3|
G4-03|37.79|37.65|ground|ground_failure|lateral_spreading|A|Gölbaşı lakeside|2023-02-28|Lateral spreading, cumulative ~2 m toward the lake (drone survey)|Fig. 4.4–4.5|reference coordinate of the spread area
G4-04|37.78686|37.63738|building|damage|settlement;liquefaction|A|Gölbaşı||Uniform settlement of buildings|Fig. 4.8|
G4-05|37.78994|37.65102|building|damage|settlement;liquefaction|A|Gölbaşı||About 20 cm settlement, no tilt (GF3, D1)|Fig. 4.9|minus sign on latitude in source
G4-06|37.79000|37.65115|building|damage|settlement;liquefaction|A|Gölbaşı||About 30 cm settlement, no tilt (GF3, D0)|Fig. 4.9|minus sign on latitude in source
G4-07|37.79003|37.65122|building|damage|settlement;liquefaction|A|Gölbaşı||About 99 cm settlement, no tilt (GF3, D1)|Fig. 4.9|
G4-08|37.78978|37.65076|building|damage|settlement;liquefaction|A|Gölbaşı||About 10 cm settlement, ~1° tilt (GF2, D0)|Fig. 4.9|
G4-09|37.78981|37.65089|building|damage|settlement;liquefaction|A|Gölbaşı||About 12 cm settlement (GF2, D0)|Fig. 4.10|
G4-10|37.78966|37.65089|building|damage|settlement;liquefaction|A|Gölbaşı||About 30 cm settlement (GF3, D1)|Fig. 4.10|
G4-11|37.78969|37.65099|building|damage|settlement;liquefaction|A|Gölbaşı||About 18 cm settlement (GF2, D0)|Fig. 4.10|
G4-12|37.78976|37.65113|building|damage|settlement;liquefaction|A|Gölbaşı||About 10 cm settlement (GF2, D0)|Fig. 4.10|
G4-13|37.78984|37.65125|building|damage|settlement;liquefaction|A|Gölbaşı||About 20 cm settlement (GF2, D1)|Fig. 4.11|
G4-14|37.78996|37.65139|building|damage|settlement;liquefaction|A|Gölbaşı||About 5° tilt and 28 cm settlement (GF3, D0)|Fig. 4.11|
G4-15|37.79014|37.65161|building|damage|settlement;liquefaction|A|Gölbaşı||About 3° tilt and 23 cm settlement (GF3, D1)|Fig. 4.11|
G4-16|37.787737|37.642873|building|minor_damage|settlement|A|Gölbaşı|2023-03-30|2-storey cinder-block house: negligible settlement, crack on south side, garage tilted ~1°|Fig. 4.12a|
G4-17|37.787876|37.642883|road|damage|settlement|A|Gölbaşı|2023-03-30|Road and sidewalk ground disturbance next to settled buildings|Fig. 4.12a|
G4-18|37.787935|37.642983|building|damage|settlement|A|Gölbaşı|2023-03-30|5-storey building: notable settlement affecting attached garage|Fig. 4.12b|
G4-19|37.787712|37.643074|building|damage|settlement|A|Gölbaşı|2023-03-30|House south wall: crack of about 10 cm|Fig. 4.12c|
G4-20|37.787559|37.642979|building|damage|settlement|A|Gölbaşı|2023-03-30|2-storey multi-residential with partial basement: over 1.1 m settlement at entrance, ~20 cm differential|Sec. 4.1.2(a)|
G4-21|37.787781|37.642868|building|damage|settlement|A|Gölbaşı|2023-03-30|Deck over partial basement collapsed|Fig. 4.13b|
G4-22|37.789046|37.642642|building|minor_damage|settlement|A|Gölbaşı|2023-03-30|5-storey with basement: structurally sound, settlement over 10 cm, ground cracks|Sec. 4.1.2(b)|
G4-23|37.789318|37.642494|building|damage|settlement|A|Gölbaşı|2023-03-30|5-storey without basement: significant settlement, ~45 cm extensional cracking|Sec. 4.1.2(b)|
G42-01|36.59431|36.16419|road|no_damage|none|SEQ|İskenderun, Atatürk Blvd waterfront park||No ejecta observed in the park|Fig. 4.17|
G42-02|36.59431|36.16426|road|damage|liquefaction|SEQ|İskenderun, Atatürk Blvd||Sand ejecta covering the road|Fig. 4.18|
G42-03|36.59456|36.16024|other|damage|lateral_spreading|SEQ|İskenderun waterfront boardwalk|2023-03-02|Cracks up to 16.5 cm, base-course ejecta|Fig. 4.19|
G42-04|36.59573|36.16206|other|damage|lateral_spreading;settlement|SEQ|İskenderun waterfront amphitheatre|2023-03-02|About 23 cm vertical and 33 cm horizontal displacement|Fig. 4.20|
G42-05|36.812645|36.181357|ground|ground_failure|liquefaction|SEQ|Listed under İskenderun||Sand ejecta|Fig. 4.22|latitude falls near Dörtyol, not İskenderun — verify
G42-06|36.589045|36.176512|building|damage|settlement|SEQ|İskenderun, Çay district||Buildings settled 35–50 cm|Fig. 4.23|
G42-07|36.591661|36.175382|road|damage|liquefaction|SEQ|İskenderun, Atatürk Blvd||Ejecta 10–25 cm thick on road|Fig. 4.24|
G42-08|36.59147|36.174378|road|damage|lateral_spreading|SEQ|İskenderun, Atatürk Blvd||Lateral spreading cracks about 25–35 cm|Fig. 4.25|
G42-09|36.59308|36.175733|port|damage|lateral_spreading;settlement|SEQ|İskenderun port, dock and breakwater||Lateral spreading 50–100 cm; port settled 80–100 cm; boulders moved 3–15 m|Fig. 4.26|
G42-10|36.603545|36.19225|port|damage|liquefaction;lateral_spreading|SEQ|İskenderun, private port||Sand boils, cracks, gravel ejecta, 25–50 cm lateral spreading; port not functioning|Fig. 4.27|
G42-11|36.59356|36.15827|seawall|damage|lateral_spreading|SEQ|İskenderun, lateral spread LS-1|2023-03-28|Rubble-mound seawall 0.5–0.8 m lower|Fig. 4.29a|
G42-12|36.59333|36.15809|road|damage|lateral_spreading|SEQ|İskenderun, near shorefront|2023-03-28|Pavement separation|Fig. 4.29b|
G42-13|36.59299|36.15882|road|damage|lateral_spreading|SEQ|İskenderun, Atatürk Blvd|2023-03-28|Pavement crack|Fig. 4.29c|
G42-14|36.59340|36.15866|road|damage|lateral_spreading|SEQ|İskenderun, curb and bike lane|2023-03-28|Curb separation|Fig. 4.29d|
G42-15|36.59367|36.167191|seawall|damage|lateral_spreading|SEQ|İskenderun, lateral spread LS-2|2023-04-01|Start of lateral spread; sunken bench; spreading along restaurant patio wall|Fig. 4.30a–b|
G42-16|36.593392|36.167236|other|damage|lateral_spreading|SEQ|İskenderun, restaurant patio|2023-04-01|Cracks near column|Fig. 4.30c|
G42-17|36.593433|36.166759|seawall|damage|lateral_spreading|SEQ|İskenderun, lateral spread LS-3|2023-04-01|Start of lateral spread|Fig. 4.31a|
G42-18|36.59300|36.16870|seawall|damage|lateral_spreading|SEQ|İskenderun, walkway and seawall|2023-03-28/2023-04-01|Seawall rubble ~1 m higher and parapet more damaged on the second visit|Fig. 4.32a–b|
G42-19|36.590752|36.176647|road|damage|lateral_spreading|SEQ|İskenderun Çay district, LS-5|2023-04-01|Separated pavement block ~2 m wide, over 30 m long, ~5 cm drop, 10–20 cm cracks|Fig. 4.36b|
G42-20|36.590597|36.176781|building|damage|settlement;lateral_spreading|SEQ|İskenderun Çay district|2023-04-01|5 cm crack aligned with foundation|Fig. 4.36d|
G42-21|36.590435|36.177746|wall|damage|lateral_spreading;settlement|SEQ|İskenderun Çay district, LS-6|2023-03-28|Lot boundary wall: extension cracks over 17 cm across 8 m (>2% strain)|Fig. 4.37b|
G42-22|36.590458|36.17794|building|damage|settlement;lateral_spreading|SEQ|İskenderun Çay district, Kaan Ela #24|2023-03-28|Deep foundation; void from fill failure along perimeter|Fig. 4.37d|
G42-23|36.591476|36.178898|port|damage|lateral_spreading|SEQ|İskenderun Çay district, boat dock||Sand boils and cracking along dock perimeter|Fig. 4.35|
G42-24|36.591183|36.169776|road|damage|flooding_post_eq|SEQ|İskenderun commercial district|2023-03-29|Flooding of streets after coastal settlement|Fig. 4.40a|
G42-25|36.582926|36.168968|road_tunnel|damage|flooding_post_eq|SEQ|İskenderun, D817 U-box underpass|2023-03-28|About 1 m of water and sand reported by drivers|Sec. 4.2.5|
G42-26|36.5829499|36.1691332|retaining_wall|no_damage|none|SEQ|İskenderun, D817 underpass|2023-03-28|Negligible damage to retaining wall|Fig. 4.43a|
G42-27|36.59018|36.17715|building|damage|settlement|SEQ|İskenderun Çay district, No. 34 Ersoz|2023-03-27|Settlement 35/44/23/14 cm at NE/SE/SW/NW corners; minimal exterior damage|Sec. 4.2.6(a)|
G42-28|36.590605|36.177820|building|damage|settlement|SEQ|İskenderun Çay district, single-storey steel restaurant|2023-03-28|Hog's-back deformation, tension cracks in floor|Sec. 4.2.6(b)|
G42-29|36.5907337|36.177843|building|damage|settlement|SEQ|İskenderun Çay district, 5-storey next to restaurant|2023-03-28|Relative settlement about 40–51 cm|Fig. 4.47|
G42-30|36.590763|36.178930|building|damage|settlement|SEQ|İskenderun, No. 26 Atatürk Blvd||Hog's-back ground deformation in courtyard|Sec. 4.2.6(c)|
G42-31|36.590803|36.179113|building|damage|settlement|SEQ|İskenderun, No. 28 Atatürk Blvd||Hog's-back ground deformation in courtyard|Sec. 4.2.6(c)|
G42-32|36.590519|36.179021|building|damage|settlement|SEQ|İskenderun, No. 16 Bahçeli Sahil Evler Cd.||Hog's-back ground deformation; settlement up to ~72 cm estimated|Sec. 4.2.6(c)|
G42-33|36.590562|36.179196|building|damage|settlement|SEQ|İskenderun, No. 14 Bahçeli Sahil Evler Cd.||Hog's-back ground deformation in courtyard|Sec. 4.2.6(c)|
G42-34|36.5925941|36.166185|building|minor_damage|liquefaction|SEQ|İskenderun, No. 33 Mareşal Fevzi Çakmak Cd.|2023-03-28|Settled under 10 cm with slight centre sag|Fig. 4.50|
G43-01|36.817203|36.182253|road|damage|lateral_spreading|SEQ|Dörtyol|2023-03-03|Large crack, moist soil at about 50 cm depth|Fig. 4.53a|
G43-02|36.817305|36.182039|road|damage|lateral_spreading;liquefaction|SEQ|Dörtyol, by orchard|2023-03-03|Crack 10.5 m long and 2.5 m wide with ejecta|Fig. 4.53b|
G43-03|36.818331|36.181038|ground|ground_failure|liquefaction|SEQ|Dörtyol, tangerine orchard||Sand boil 5 × 5.6 × 0.2 m|Fig. 4.54|
G43-04|36.820771|36.173860|port|damage|lateral_spreading;liquefaction|SEQ|Dörtyol, Fisherman's Wharf|2023-03-03|Settlement up to 75 cm, lateral movement 70–80 cm, sand boils|Fig. 4.55–4.56|
G43-05|36.79628|36.19710|building|damage|settlement|SEQ|Dörtyol, Öğmeiş neighbourhood|2023-03-03|Settlement, cracking, misaligned garage door|Fig. 4.57|
G45-01|37.4123|36.9066|bridge|minor_damage|shaking|A|Bridge near Kılılı, Türkoğlu|2023-03-04|Good performance; max 15 cm horizontal offset at NW abutment|Fig. 4.64|
G45-03|37.3752|36.8676|pipeline_water|damage|unknown|A|Culvert under road south of Türkoğlu Lojistik|2023-03-04|Damaged pipe section, possible fine-grained ejecta|Fig. 4.66b|
G45-04|37.370574|36.869232|road|damage|fault_rupture|A|Road south of Türkoğlu Lojistik|2023-03-04|5.7 m road section damaged, 3.2 m horizontal offset|Fig. 4.66a|rupture trace near Türkoğlu — use to check TR-03
G46-01|36.248721|36.199764|bridge|damage|shaking|SEQ|D817 bridge over the Orontes, Antakya|2023-03-31|Open; compression at deck end, flexural cracking, shear-key spalling, shear spalling at pile tops|Fig. 4.67–4.69|date printed as 2022 in source
G46-02|36.248709|36.199016|ground|ground_failure|landslide|SEQ|D817 bridge, NW bank|2023-03-31|30–40 cm lateral and 50–60 cm vertical bank movement|Fig. 4.70a|date printed as 2022 in source
G46-03|36.232885|36.185190|bridge|damage|shaking|SEQ|Utku Acun Cadiz bridge over the Orontes, Antakya|2023-03-31|Open; east abutment tilted 1–2°, gap over 12 cm; deck shifted ~17 cm north; ground cracks|Fig. 4.71–4.72|date printed as 2022 in source
G46-04|36.215483|36.162144|bridge|damage|shaking;settlement|SEQ|Bekir Karabacak bridge over the Orontes, Antakya|2023-03-31|EB deck 37 cm above roadway; pavement buckling over 40 cm; wingwall failures|Fig. 4.73–4.75|date printed as 2022 in source
G46-05|36.254522|36.203283|bridge|damage|shaking;landslide|SEQ|Hatay Stadium bridge over the Karasu, Antakya|2023-03-31|Closed to regular traffic; cracking/spalling of beams and abutments, right-lateral offset, deck misalignment, slumping under west end|Fig. 4.76–4.80|date printed as 2022 in source
G46-06|36.253994|36.202873|power_line|damage|landslide|SEQ|Karasu river banks at Hatay Stadium bridge|2023-03-31|Translational and rotational bank failures affecting transmission lines|Fig. 4.80b|date printed as 2022 in source
G46-07|36.272610|36.207843|bridge|no_damage|none|SEQ|Hatay State Hospital bridge over the Karasu|2023-03-31|Open to traffic, appeared structurally sound (drive-by)|Sec. 4.6.5|date printed as 2022 in source
G46-08|36.27264|36.208344|bridge|damage|shaking|SEQ|Old bridge south of Hatay Hospital bridge|2023-03-31|Three easternmost spans collapsed; slumping on east bank|Fig. 4.81|date printed as 2022 in source
G6-01|38.3496859|38.2791342|hospital|minor_damage|shaking|SEQ|Malatya Women's and Children's Hospital||Base-isolated; ~4 cm isolator displacement, non-structural damage (ceilings, sprinklers, partitions)|Table 6.2–6.3|
G6-02|38.3470549|38.3343532|hospital|damage|shaking|SEQ|Battalgazi State Hospital, Malatya||Isolator displacement 17 cm (9 cm residual), rust and off-centre isolators, masonry cracking|Table 6.2–6.3|
G7-01|37.9236|37.8773|road_tunnel|damage|unknown|A|Erkenek tunnel, highway D850 (south bore)|2023-03-20|Collapse of parts of the inner liner; longitudinal cracking of the outer casing|Fig. 7.8|
G8-01|38.31854|38.051208|dam|damage|liquefaction;shaking|SEQ|Sultansuyu Dam||Upstream-face scarps, toe deformation, sand boils, crest cracks up to 2 m lateral and 4 m deep|Sec. 8|
G8-02|38.041488|37.885133|dam|minor_damage|shaking|B|Sürgü Dam||Crest cracks 5 cm vertical, 10–15 cm horizontal; superficial outlet damage|Sec. 8|
G8-03|37.46874|37.239213|dam|damage|shaking;rockfall|A|Kartalkaya Dam||Crest cracks 15–35 cm, wingwall damage, rockfalls|Sec. 8|
G8-04|37.156133|36.514218|dam|damage|liquefaction;shaking|A|Arıklıkaş Pond||Crest widening up to 2.2 m, upstream scarps, sand boils, minor spillway wall cracks|Sec. 8|
G8-05|36.194258|36.326858|dam|damage|liquefaction;lateral_spreading|SEQ|Yarseli Dam||Crest cracking 15–25 cm lateral; downstream sand boils and lateral spreading|Sec. 8|
G8-06|36.336036|36.548310|dam|damage|shaking;settlement|SEQ|Reyhanlı Dam||Crest lateral deformation 1.0–1.2 m and settlement up to 1 m|Sec. 8|
G8-07|37.934257|38.035615|dam|damage|fault_rupture|A|Erkenek Dam||3.4 m fault offset through dam body; bottom outlet conduit ruptured|Sec. 8|
G9-01|36.161688|36.219966|ground|ground_failure|landslide|SEQ|Tepehan landslide||Large ground cracks, translated blocks, mass wasting in olive grove|Sec. 9|
G9-02|37.818237|37.633028|ground|ground_failure|rockfall|A|Hills west of Gölbaşı||Rockfalls|Sec. 9|
G9-03|37.540783|37.347587|ground|ground_failure|rockfall|A|West of Pazarcık||Rockfalls|Sec. 9|
G9-04|37.990623|38.196125|ground|ground_failure|rockfall|SEQ|Near Çelikhan||Rockfalls|Sec. 9|
G9-05|37.863212|37.76272|road|damage|rockfall|A|Malatya–Kahramanmaraş highway below Erkenek tunnels||Rockfalls onto highway|Sec. 9; Moss et al. 2025|
"""

# Appendix A: sites visited by the lifelines team. ID | lat | lon | category | description | PGA (g) for M7.8
APPX_A = r"""
1|36.8546|36.1727|LPG, Terminal|LPG Rubis|0.22
2|37.0495|35.2748|Substation|TEIAS Distribution Substation No. 1 – TR 1844|0.06
3|36.1897|36.1514|Bridge|Sevgi Parkı|0.70
4|36.1922|36.1517|Bridge|D420|0.70
5|37.0490|35.2817|Substation|TEIAS Distribution Substation No. 2 – TR 1440|0.07
6|36.1953|36.1565|Bridge|Mehmet Yeloğu Köprüsü|0.50
7|36.5907|36.1759|Water|WW Pump, near port|0.23
8|36.1969|36.1569|Bridge|Atatürk Parkı Pedestrian Bridge|0.60
9|37.0479|35.2555|Substation|TEIAS Distribution Substation No. 3 – TR 1892|0.07
10|36.5758|36.1682|Water|İskenderun Water Distribution System Manager|0.27
11|36.2001|36.1591|Bridge|Asi Sokak Pedestrian Bridge|0.58
12|36.2024|36.1610|Bridge|Ata Köprüsü Bridge|0.57
13|36.2043|36.1616|Bridge|Mustafa Rasih|0.57
14|36.2066|36.1618|Bridge|Semih Azmi|0.58
15|36.2100|36.1619|Bridge|Yavuz Sultan Selim|0.59
16|36.2154|36.1621|Bridge|Bekir Karabacak|0.61
17|36.2288|36.1335|General|meet with Parl. Rep.|1.01
18|36.9705|35.6471|Industrial Facility|Cesan Asphalt Plant|0.09
19|36.2207|36.1638|Road|Embankment Failure|0.63
20|36.2329|36.1851|Bridge|Bridge|0.57
21|36.9756|35.6031|Industrial Facility|Industrial district east of Adana|0.08
22|36.2401|36.1051|Water|Meet with Antakya Water Director|0.86
23|36.2414|36.1914|Bridge|Bridge|0.56
24|37.0073|35.3615|General|Firefighter station|0.06
25|36.2288|36.1335|General|meet with head of emergency extreme event facility|1.01
26|36.2487|36.1997|Bridge|Cevre Yolu|0.55
27|36.2724|36.2078|Bridge|Hatay Devlet|0.62
28|36.2063|36.1598|General|drive through damaged Antakya|0.60
29|36.3307|36.1956|University|Mustafa Kemal University Campus and Hospital|0.71
30|36.4598|36.3496|Water, WWTP|Kırıkhan WWTP|0.60
31|36.3228|36.2148|Water, WWTP|Serinyol WWTP|0.72
32|36.2404|36.2146|Bridge|Bridge|0.61
33|36.2546|36.2034|Bridge|Bridge by Hatay Stadium|0.61
34|36.2504|36.2081|Water, WWTP|Narlıca Atıksu Arıtma WWTP|0.57
35|36.0586|35.9637|Water, WWTP|Samandağı Wastewater Treatment Plant|0.21
36|36.2113|36.1984|General|Debris Disposal Site|0.47
37|36.1638|36.0287|Water, TP|Karaçay WTP|0.42
38|36.1951|36.1773|General|Antakya Castle – aerial views of valley|0.35
39|36.1492|36.0836|Transmission Tower|Failed Transmission Tower|0.49
40|36.1869|35.9888|Dam|DSİ Büyük Karaçay Dam|0.31
41|36.2051|36.1140|Substation|Hatay 380 kV TEIAS Substation|1.10
42|36.2007|36.1569|General|drive through damaged Antakya|0.62
43|36.3646|36.2727|Airport|Hatay Airport|0.70
44|37.3726|36.4616|Dam|Berke Barajı|0.14
45|36.4037|36.2795|Bridge|Bridge|0.64
46|37.3539|36.4357|Substation|Berke Dam Substation|0.17
47|36.4298|36.3083|Bridge|Bridge|0.64
48|36.4655|36.3799|Bridge|Kırıkhan Yolu|0.55
49|36.4833|36.4064|Water, storage|Leaning water tower|0.47
50|37.1032|36.6464|General|Rockfalls and spreads, walls, train tracks|1.35
51|36.5048|36.4121|Bridge|Bridge|0.48
52|37.1014|36.6525|Bridge|Highway bridge|1.37
53|37.3790|36.9004|Road/Culvert|Highway D360 Culvert|0.51
54|37.0993|36.6484|Recording Station|TK 2708|1.47
55|37.1025|36.6565|Substation|TEIAS Fevzipaşa 154 kV Substation|1.38
56|36.5898|36.1500|Bridge|Cengiz Topel|0.22
57|36.5891|36.1502|Bridge|Yaşar Doğü|0.22
58|36.5855|36.1523|Bridge|Bridge|0.26
59|37.1690|36.7589|Water, WWTP|Nurdağı WWTP|0.62
60|36.5830|36.1578|Bridge|505 Sokak|0.27
61|36.5798|36.1635|Bridge|Bridge|0.28
62|36.5783|36.1650|Bridge|Sadık Ahmet|0.26
63|36.5765|36.1672|Bridge|Pınar Başı|0.27
64|36.5756|36.1732|Bridge|Süleyman Şah|0.26
65|36.5748|36.1801|Bridge|Bridge|0.26
66|36.5753|36.1818|Bridge|Midyat|0.27
67|37.0157|36.1038|Industrial Facility|Osmaniye Industrial District|0.15
68|37.0842|37.3871|Water, Utility|Gaski Water|0.20
69|37.0598|36.2184|Bridge|Musa Şahin|0.18
70|37.0546|36.2318|Bridge|Atatürk|0.18
71|37.0485|36.2493|Bridge|Dereobası|0.17
72|37.0479|36.2693|Bridge|Zorkun|0.16
73|36.6914|36.2091|Coal Plant|İskenderun Coal Plant|0.26
74|37.5105|36.9051|Bridge|Aksu|0.34
75|37.5145|36.9059|Bridge|Bridge|0.36
76|37.5694|36.9173|Bridge|Orhan Sezal Yolu|0.32
77|37.6110|36.7963|Bridge|Ceyhan|0.18
78|37.2157|37.3027|Water, storage|100,000 Ton Field (pipe storage 1, prestressed)|0.26
79|37.2711|37.1146|Water, source/pumps|Gaski Mizmilli water source pumps|0.44
80|37.1041|37.3967|Water, storage|Pipe Storage 2 (steel)|0.20
81|37.7888|37.6497|General|Liquefaction/tilting buildings|0.51
82|36.4494|36.2749|LPG, Plant|Hasgaz LPG Tank Facility|0.64
83|37.8666|37.7744|Dam|River Dam|0.40
84|37.9236|37.8773|Tunnel|Erkenek Tunnel|0.33
85|37.8393|37.6977|Bridge|Göksu|0.41
86|36.2122|36.1599|General|drive through damaged Antakya|0.62
87|37.1794|36.7056|Viaduct|Viaduct|0.48
88|37.1694|36.7315|Viaduct|Viaduct|0.63
89|36.7113|36.4993|Viaduct|Viaduct|0.65
90|36.7928|36.5368|Water, WWTP|WWTP Hassa|0.70
91|36.5879|36.1469|Water, WWTP|WWTP İskenderun|0.22
92|37.1815|36.7221|Silo|Granary 1 – Nurdağı|0.58
93|36.5006|36.3730|Silo|Granary 2 – Kırıkhan|0.70
94|36.5010|36.3797|Silo|Granary 3 – Kırıkhan|0.66
95|36.9459|37.4744|Airport|Gaziantep Airport|0.15
96|36.6914|36.2091|LPG, Terminal|Aygaz LPG Tank Facility|0.26
97|37.5663|36.9527|Water|KASKİ Kahramanmaraş water and sewerage administration|0.35
98|36.8509|36.1550|LPG, Terminal|Milangaz LPG Tank Facility|0.21
99|37.0378|37.3134|University|Gaziantep University|0.22
100|37.5124|36.9363|Water/storage tower|KASKİ water storage tower (damaged)|0.41
101|37.3829|37.1362|Substation|Narlı Substation|0.57
102|37.5732|36.9479|Water/pipe repair|Water pipe repair|0.33
103|37.5739|36.9066|Water/pipe repair|Water pipe repair (2 leaks)|0.27
104|37.4030|36.8721|Industrial Facility|Kipas Starch Factory|0.53
105|37.5395|36.9662|Airport|Kahramanmaraş Airport|0.42
106|37.5812|37.0279|Water, TP|Ayvalık Su Arıtma Tesisi|0.37
107|37.5874|36.8079|University|KSU University (engineering building and physical plant)|0.17
108|37.5875|36.8255|Hospital|KSU Hospital/Clinic|0.15
109|36.2941|36.1975|Water/storage tower|Antakya water storage tower (damaged)|0.75
110|36.2408|36.1620|Substation|Substation 1 – Antakya|0.73
111|36.2399|36.1687|Substation|Substation 2 – Antakya|0.68
112|36.2280|36.1655|Substation|Substation 3 – Antakya|0.64
113|36.2094|36.1626|Substation|Substation 4 – Antakya|0.56
114|36.2076|36.1633|Substation|Substation 5 – Antakya|0.55
115|36.2074|36.1661|Substation|Substation 6 – Antakya|0.53
116|36.2200|36.1722|Substation|Substation 7 – Antakya|0.56
117|37.3012|37.1504|Readi-Mix Plant|Ready-mix plant outside Antep|0.45
118|36.5010|36.3797|Readi-Mix Plant|Tanks toppled|0.66
119|36.1881|36.1465|Water, WWTP|WWTP Antakya|0.85
120|36.3393|36.2082|Silo|Granary – Antakya|0.82
121|37.3859|37.3130|Water|Transmission pipeline (traveling along line)|0.48
122|37.0091|37.3763|Bridge|Bridge|0.19
123|37.0151|37.3981|Bridge|Mezarlık Yolu|0.16
124|37.0176|37.4068|Bridge|Bridge|0.18
125|37.0150|37.4301|Bridge|Bridge|0.16
126|37.0617|37.4602|Bridge|Bridge|0.18
127|37.0881|37.4342|Bridge|Bridge|0.17
128|37.0839|37.4240|Bridge|Bridge|0.19
129|37.6577|37.4507|Water|Water pipe fault crossing|0.69
130|37.0809|37.3148|Bridge|Bridge|0.22
131|37.8173|37.4636|Water/source|Düzbağ water source|0.28
132|37.8171|37.4568|Water|Düzbağ water control structure|0.22
133|37.7611|37.4718|Water/tunnel|Tunnel: water pipe – entrance|0.30
134|37.6253|36.8010|Dam|Kılavuzlu Dam|0.18
135|37.7300|37.4702|Water/tunnel|Tunnel: water pipe – exit|0.43
136|37.6885|37.4527|Water|Pipeline vault – damaged|0.61
137|37.6758|36.8493|Dam|Menzelet Dam|0.18
138|37.1644|36.7684|Substation|Substation 8 – Nurdağı|0.60
139|37.1713|36.7500|Substation|Substation 9 – Nurdağı|0.62
140|37.0145|36.6247|Substation|Substation 10 – İslahiye|0.66
141|36.9437|36.5360|Substation|Substation 11 – İslahiye|0.44
142|37.1028|36.6501|Substation|Substation 12 – Fevzipaşa|1.37
143|37.5711|36.9703|LPG|LPG Storage Facility|0.36
144|37.3507|36.8194|LPG|LPG Production Facility|0.55
145|37.1883|36.7608|Industrial Facility|Corn Oil Plant|0.59
146|38.3470|37.0259|Coal Plant|Afşin Coal Plant A|0.09
147|37.0809|37.3148|Bridge|Bridge|0.22
148|38.2231|37.2108|Bridge|Söğütlü Çay Köprüsü|0.13
149|38.2175|37.1973|Bridge|Tepebaşı|0.13
150|38.2148|37.1870|Bridge|Şehit Jandarma Uzman Çavuş|0.12
151|38.2098|37.1807|Bridge|Esentepe|0.10
152|38.2052|37.1804|Bridge|Binali Yıldırım|0.10
153|38.2006|37.1862|Bridge|Hamid-i Veli|0.07
154|38.1995|37.1877|Bridge|Ulu Cami|0.10
155|38.1986|37.1879|Bridge|Pedestrian Bridge|0.10
156|38.1974|37.1895|Bridge|Pedestrian Bridge|0.10
157|38.1972|37.1902|Bridge|Köprübaşı|0.10
158|38.1972|37.1913|Bridge|Pedestrian bridge – support settlement|0.10
159|38.1977|37.1927|Bridge|Bridge|0.10
160|38.3534|36.9820|Coal Plant|Afşin Coal Plant B|0.09
161|38.1982|37.1941|Bridge|Pedestrian Bridge|0.10
162|38.1968|37.1953|Bridge|Göktürk|0.10
163|38.1962|37.2076|Bridge|Kerkük|0.12
164|37.4703|37.0253|Fault Scars|First fault scar reviewed in the open field|0.64
165|37.4638|37.0187|Fault Scars and Substation|Kapıçam Substation near first fault crossing|0.62
166|37.4801|37.0422|Fault Scars|Second fault scar on highway to Antep|0.63
167|38.2558|36.9439|Water, WWTP|WWTP Afşin|0.09
"""

# Appendix A IDs with damage stated in the row text or the report body.
# id -> (label, cause, description)
APPX_A_DAMAGE = {
    19: ("damage", "unknown", "Road embankment failure"),
    29: ("minor_damage", "shaking", "Infill cracks at campus substation; infill/parapet damage; fallen hospital ceiling tiles"),
    30: ("damage", "shaking", "Collapsed central dividing wall in aeration tank; damaged submerged piping"),
    31: ("damage", "shaking;settlement", "Partially collapsed dividing wall; ~16 cm free-field settlement broke buried piping; generator displaced ~30 cm"),
    34: ("damage", "liquefaction;settlement", "Liquefaction ejecta; 4–15 cm settlement; displaced and fractured pipe supports"),
    37: ("damage", "shaking", "Unreinforced masonry infill partially collapsed near chlorine gas canisters"),
    39: ("damage", "unknown", "Failed transmission tower"),
    49: ("damage", "unknown", "Leaning water tower"),
    50: ("damage", "rockfall;lateral_spreading", "Rockfalls and spreads, walls, train tracks (see TR-09)"),
    81: ("damage", "liquefaction", "Liquefaction and tilting buildings"),
    99: ("minor_damage", "shaking", "Minor infill cracking; library cracking and stair spalling with shoring"),
    100: ("damage", "unknown", "Water storage tower damaged"),
    102: ("damage", "unknown", "Water pipe repair"),
    103: ("damage", "unknown", "Water pipe repair, 2 leaks"),
    107: ("minor_damage", "shaking", "Very little cracking of finishes"),
    108: ("damage", "shaking", "Infill-to-column cracking, expansion joint damage, rooftop structure failure"),
    109: ("damage", "unknown", "Water storage tower damaged"),
    118: ("damage", "shaking", "Tanks toppled"),
    136: ("damage", "unknown", "Pipeline vault damaged"),
    158: ("damage", "settlement", "Pedestrian bridge support settlement"),
}

APPX_A_ASSET = [
    ("transmission tower", "power_line"), ("substation", "power_substation"), ("coal plant", "power_plant"),
    ("lpg", "lpg_facility"), ("bridge", "bridge"), ("viaduct", "viaduct"), ("tunnel", "tunnel"),
    ("road", "road"), ("dam", "dam"), ("wwtp", "wastewater_plant"), ("water", "water_facility"),
    ("airport", "airport"), ("hospital", "hospital"), ("university", "building"), ("silo", "silo"),
    ("industrial", "industrial"), ("readi-mix", "industrial"), ("recording", "recording_station"),
    ("fault scars", "ground"), ("general", "other"),
]


def appx_asset(category, desc):
    c = category.lower()
    if "fault scars and substation" in c:
        return "power_substation"
    if c == "general" and "train tracks" in desc:
        return "railway"
    if c == "general" and "buildings" in desc.lower():
        return "building"
    if c.startswith("water/tunnel"):
        return "pipeline_water"
    if "pipe" in c or "pipe" in desc.lower():
        return "pipeline_water"
    for key, asset in APPX_A_ASSET:
        if key in c:
            return asset
    return "other"


def parse_obs():
    rows = []
    for line in OBS.strip().splitlines():
        p = [x.strip() for x in line.split("|")]
        ref, lat, lon, asset, label, cause, ev, place, obs, desc, fig, note = p
        rows.append(dict(ref=ref, lat=float(lat), lon=float(lon), asset=asset, label=label, cause=cause,
                         event=ev, place=place, observed=obs or None, description=desc, figure=fig, note=note))
    return rows


def parse_appx():
    rows = []
    for line in APPX_A.strip().splitlines():
        i, lat, lon, cat, desc, pga = [x.strip() for x in line.split("|")]
        i = int(i)
        if i == 50 or i == 84:  # already represented by TR-09 / G7-01
            continue
        lab, cause, ddesc = APPX_A_DAMAGE.get(i, ("visited_no_info", "", ""))
        hatay = float(lat) < 36.9
        rows.append(dict(ref=f"GA-{i:03d}", lat=float(lat), lon=float(lon), asset=appx_asset(cat, desc),
                         label=lab, cause=cause, event="SEQ" if hatay or float(lat) > 38.15 else "A",
                         place=desc, observed=None,
                         description=(ddesc or f"Site visited by GEER lifelines team ({cat}); no damage detail in report"),
                         figure="Appendix A", note=f"PGA M7.8 ≈ {pga} g (report estimate)"))
    return rows
