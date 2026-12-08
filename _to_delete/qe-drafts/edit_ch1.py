"""Scratch: build an edited copy of ch1-trs.tex (no bold run-in headings, no colons, Data section rewritten).
Reads the live file, writes a copy elsewhere. Never writes to the QE folder."""
import re, sys
SRC = "/Users/allegrasaggese/Library/CloudStorage/Dropbox/Apps/Overleaf/QE-prospectus/ch1-trs.tex"
OUT = sys.argv[1]
s = open(SRC).read()

MISSED = []
def rep(a, b):
    global s
    if s.count(a) != 1:
        MISSED.append((s.count(a), a[:80]))
        return
    s = s.replace(a, b)

# ---- literature paragraphs: two colons
rep("its object from the first: the farm share of labor and land in each place.",
    "its object from the first, which is the farm share of labor and land in each place.")
rep("What remains open is that case: a service that is exported and paid for by foreign demand.",
    "What remains open is that case, a service that is exported and paid for by foreign demand.")

# ---- figure caption and table note
rep(r"\caption{Left: exports of goods and services. Above each bar, tourism's share of all exports, and inside, its share of services exports. Right: spending by foreign visitors. Holiday visitors are 9\% of arrivals and 41\% of spending. Sources: National Bank of Rwanda, balance of payments. National Institute of Statistics of Rwanda (NISR), Travel Expenditure Survey.}",
    r"\caption{The left panel shows exports of goods and services. Above each bar is tourism's share of all exports, and inside is its share of services exports. The right panel shows spending by foreign visitors. Holiday visitors are 9\% of arrivals and 41\% of spending. The sources are the balance of payments of the National Bank of Rwanda and the Travel Expenditure Survey of the National Institute of Statistics of Rwanda (NISR).}")
rep(r"Descriptive statistics. Census: Population and Housing Census, 10\% sample, 381 sectors outside Kigali City. Labour Force Survey: ages 16 to 64 outside Kigali City. Crop output: 15 major crops, with fixed prices equal to median farm-gate prices of 2018 to 2022.",
    r"Descriptive statistics. The Census rows use the 10\% sample of the Population and Housing Census, 381 sectors outside Kigali City. The Labour Force Survey rows cover ages 16 to 64 outside Kigali City. Crop output covers 15 major crops, with fixed prices equal to median farm-gate prices of 2018 to 2022.")

# ---- Data section: new table and text, one fixed order for every group
a = s.index(r"\begin{table}[h]" + "\n" + r"\centering\small" + "\n" + r"\caption{Data sources}")
b = s.index("% ---------------------------------------------------------------------\n\\subsection{Preliminary evidence}")
DATA = r"""The chapter uses three groups of data, listed in Table~\ref{tab:ch1-data}. For each group I state who collects it, what one observation is, the finest geography, what I take from it, and its limits.

\begin{table}[h]
\centering\small
\caption{Data sources}
\label{tab:ch1-data}
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.23\textwidth}>{\raggedright\arraybackslash}p{0.11\textwidth}>{\raggedright\arraybackslash}p{0.17\textwidth}>{\raggedright\arraybackslash}p{0.10\textwidth}>{\raggedright\arraybackslash}p{0.28\textwidth}@{}}
\toprule
Source & Years & Observations & Finest unit & Used for \\
\midrule
\multicolumn{5}{@{}l}{\emph{Group 1. Census}} \\
Population and Housing Census, 10\% sample & 2002, 2012, 2022 & 3.17 million persons & Sector & Workers by industry, population, previous district of residence, schooling \\
\midrule
\multicolumn{5}{@{}l}{\emph{Group 2. Household and farm surveys}} \\
Household Living Conditions Survey (EICV) & 2000--2024, six rounds & 71,681 households & District & Wages in every job, farm output, land and parcel rents, consumption \\
Labour Force Survey & 2017--2025 & 720,947 person interviews & District & Employment by industry, earnings, hours, subsistence farming \\
Agricultural Household Survey & 2017, 2020, 2024 & 30,447 households & District & Crops, land tenure, parcel rents and values, farm inputs \\
Seasonal Agricultural Survey & 2013--2025 & 632,756 plot-crop records from 2017 & District & Crop area, production and yield by season \\
\midrule
\multicolumn{5}{@{}l}{\emph{Group 3. Spatial and national series}} \\
Forest cover & 1990--2024 & 416 sectors by year & Sector & Natural forest area and forest loss \\
Land cover & 2000--2020, every five years & 416 sectors & Sector & Cropland and built-up shares of land \\
Village reference land prices & 2021 & 14,794 villages & Village & Land price per square meter \\
Boundaries & 2022, 2026 & 416 sectors, 2,148 cells, 14,823 villages & Village & Distance from each sector, cell and village to the nearest park \\
Park visits & 2005--2025 & 3 parks by 19 years & Park & Visits by park and year, which measure the tourism shock \\
Travel Expenditure Survey & 2015--2025 & Published tables & National & Visitor arrivals and spending by purpose of visit \\
Balance of payments & 2017--2025 & National, annual & National & Exports of goods and services, travel receipts \\
\bottomrule
\end{tabular}
\end{table}

The first group is the Population and Housing Census of 2002, 2012 and 2022, collected by the National Institute of Statistics of Rwanda (NISR). One observation is a person in the public 10\% sample, 3.17 million in total. The finest geography is the sector, and the Census is the only labor source that reaches below the district. I take from it workers by industry, the adult population, schooling and the previous district of residence. It has three limits. It is a sample of the full count, flat at 10\% in 2002 and 2012 and with weights of 8.7 to 19 in 2022, so sector estimates carry sampling error. It records the main job only. And in 2022 farming counts as work only if it is mainly for the market, so a comparison of 2022 with earlier waves mixes this change in definition with real change. For these reasons outcomes are measured per adult, and tests are run at sector or person level with standard errors clustered by district (27 clusters) and wild cluster bootstrap $p$-values.

The second group is the household and farm surveys, also collected by NISR. These are the Household Living Conditions Survey, the Labour Force Survey, the Agricultural Household Survey and the Seasonal Agricultural Survey. One observation is a household, a person interview or a plot, and each survey is a representative sample. The finest geography in the public files is the district. I take from them wages, hours, farm output, land and parcel rents, which the Census does not record. Their limit is geography. With 30 districts they cannot support a test across space, so I use them to measure prices and quantities and not to compare places near and far from a park.

The third group is spatial and national series. Forest cover and land cover come from satellite products and are summed to the 416 sectors. Reference land prices are published for 14,794 villages in 2021. Park visits are published by park and year from 2005. Visitor spending by purpose comes from the Travel Expenditure Survey, and exports and travel receipts from the balance of payments. One observation is a sector, a village, a park in a year, or the country in a year. I take from them the land outcomes, the size of the tourism shock and the scale of tourism in exports. Their limit is that the tourism series are national or by park, so they date the shock but do not locate it below the park.

Four items are requested to extend the analysis. The first is Census extracts at the cell, the unit below the sector. The second is survey records with sector codes, since the public files identify the district only. The third is park visits and revenue by park and year. The fourth is project-level spending under the government's revenue sharing scheme, which funds projects in localities that border the national parks. Each item makes one test finer. Section~\ref{sec:ch1-timeline} gives the timeline for collecting them in partnership with NISR, and the response if an item does not arrive.

"""
s = s[:a] + DATA + s[b:]

# ---- preliminary evidence
rep("The model has three parts: a choice of sector, a choice of location, and a shock that comes from tourism.",
    "The model has three parts, which are a choice of sector, a choice of location, and a shock that comes from tourism.")
rep(r"\paragraph{The value of a day on the family farm.} For farm household",
    "The first estimate is the value of a day on the family farm. For farm household")
rep(r"\paragraph{The wage off the farm.} For wage job", "The second estimate is the wage off the farm. For wage job")
rep(r"\paragraph{Answer.} Yes. A day on the family farm", "The answer to Question 1 is yes. A day on the family farm")
rep("Moving is costly: migration between", "Moving is costly, and migration between")
rep(r"\paragraph{Answer.} Yes. Services work is higher", "The answer to Question 2 is yes. Services work is higher")
rep("The gap is a description: parks sit", "The gap is a description. Parks sit")
rep("defined by industry code: accommodation and food, and arts and recreation.",
    "defined by industry code as accommodation and food, and arts and recreation.")
rep("more or less of every other kind of work, within a district:\n", "more or less of every other kind of work, within a district. The regression is\n")
rep(r"\paragraph{Answer.} Tourism-industry work goes with", "The answer to Question 3 is that tourism-industry work goes with")
rep("This is a correlation within a district: towns have", "This is a correlation within a district, since towns have")
rep(r"\paragraph{What the three answers decide.} Each answer fixes", "The three answers decide the shape of the model. Each answer fixes")
rep("Sector choice. First extension: a labor wedge", "Sector choice. The first extension is a labor wedge")
rep("The shock. Second extension: services that are not exported", "The shock. The second extension is services that are not exported")

# ---- model
rep(r"\paragraph{Why a comparison of near and far cannot give the total effect.} There are three reasons. First,",
    "A comparison of near and far cannot give the total effect of tourism, for three reasons. First,")
rep("make a related point for structural change in general: reasoning from", "make a related point for structural change in general. Reasoning from")
rep(r"\paragraph{Setup.} The starting point is \citet{lewis1954}: labor leaves farming when another sector pays more.",
    r"The starting point of the model is \citet{lewis1954}, in which labor leaves farming when another sector pays more.")
rep(r"\paragraph{Step 1, inside a location: land and labor split between two sectors.} Take the population",
    "The first step is inside a location, where land and labor split between two sectors. Take the population")
rep("so the allocation maximizes the location's income:\n", "so the allocation maximizes the location's income, which is\n")
rep(r"The split depends on relative productivity only: $\lambda$ is farming's share",
    r"The split depends on relative productivity only. The share $\lambda$ is farming's share")
rep("And the wage falls as the location fills up:\n", "And the wage falls as the location fills up, since\n")
rep(r"\paragraph{Step 2, across locations: who lives where.} With Fr\'echet tastes,",
    r"The second step is across locations, and it determines who lives where. With Fr\'echet tastes,")
rep(r"\paragraph{The response to a rise in tourism.} Let services", "The response to a rise in tourism follows from these two steps. Let services")
rep(r"\paragraph{What the model delivers that a regression cannot.} The model gives the total effect at each location, and not the gap between them.",
    "The model delivers five things that a regression cannot. It gives the total effect at each location, and not the gap between them.")
rep("It says who gains: rent near the park rises by more than the wage, and interior landowners lose.",
    "It says who gains, since rent near the park rises by more than the wage and interior landowners lose.")
rep("It gives the land outcome: farmland falls by more than farm labor,", "It gives the land outcome, in which farmland falls by more than farm labor,")
rep("And it supports counterfactuals: tourism growth since 2005 against no growth,",
    "And it supports three counterfactuals, which are tourism growth since 2005 against no growth,")
rep(r"\paragraph{What the base model holds fixed, and the extensions.} The base isolates one mechanism: tourism raises the return",
    "The base model isolates one mechanism, in which tourism raises the return")

rep(r"Finally, three numbers give every response: the farm share near the park",
    r"Finally, three numbers give every response. They are the farm share near the park")
rep(r"Census flows: $-0.28$ to $-0.31$ per 10 km", r"Census flows, $-0.28$ to $-0.31$ per 10 km")

# ---- calibration and identification
rep(r"\paragraph{Three steps.} The first step investigates", "The work proceeds in three steps. The first step investigates")
rep(r"\paragraph{Identification.} The regressions of Section", "On identification, the regressions of Section")
rep("under a stated assumption: the output elasticity of farm labor from household size,",
    "under a stated assumption. The output elasticity of farm labor is identified from household size,")
rep(r"\paragraph{A first pass at the parameters.} Taking the farm estimates",
    "A first pass at the parameters is possible with the estimates in hand. Taking the farm estimates")
rep(r"\paragraph{Predictions to take to that data.} The model gives four predictions.", "The model gives four predictions to take to that data.")

# ---- timeline
rep("Fieldwork in Rwanda: on-site work with restricted microdata at NISR.", "Fieldwork in Rwanda, with on-site work on restricted microdata at NISR.")
rep(r"\paragraph{Status.} The model is derived", "The model is derived")
rep(r"\paragraph{Data access and funding.} A formal request", "A formal request")
rep(r"\paragraph{Co-author.} This chapter is joint", "This chapter is joint")
rep(r"\paragraph{Risks.} Three risks have a stated response.", "Three risks have a stated response.")
rep("is itself the finding: it says which mechanism", "is itself the finding, because it says which mechanism")

open(OUT, "w").write(s)

# ---- checks on what a reader sees: drop comments, labels and references, then look for colons and bold
vis = "\n".join(l for l in s.split("\n") if not l.lstrip().startswith("%"))
vis = re.sub(r"\\(label|ref|eqref|cite\w*)\{[^}]*\}", "", vis)
print("not matched (text changed since I read it):", MISSED)
print("colons left:", [vis[max(0, m.start() - 40):m.start() + 20].replace("\n", " ") for m in re.finditer(":", vis)])
print("semicolons:", vis.count(";"), "| \\paragraph:", s.count("\\paragraph"), "| \\textbf:", s.count("\\textbf"))
