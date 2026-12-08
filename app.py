
import hashlib
import json
from datetime import datetime
from html import escape
from urllib.parse import urlsplit
import streamlit as st

from database import ( 
    create_tables,
    create_report_table, 
    get_reports,
    save_report
    )

from scout import run_scout
from audience import display_audience_blocks
from engagement import display_engagement_dashboard, valid_url
from figures import display_key_figure_cards
from communities import display_relevant_communities
from momentum import display_cultural_momentum


# --------------------------------------------------
# PAGE SETUP
# --------------------------------------------------

st.set_page_config(
    page_title="AWA Scout",
    page_icon="🔎",
    layout="wide"
)

st.html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
[data-testid="stMainBlockContainer"] {
    padding-top: 3rem;
}
[class*="st-key-finding_reader"] {
    --scout-accent: #b65a38;
}
[class*="st-key-finding_reader"] h3 {
    font-family: "Inter", sans-serif;
    letter-spacing: -0.025em;
}
[class*="st-key-finding_reader"] h3.scout-section-heading {
    font-family: "Source Sans 3", "Source Sans Pro", sans-serif;
    font-size: .85rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: .08em;
    color: #6b7280;
    background: rgba(107, 114, 128, .09);
    border-radius: 5px;
    padding: .65rem .85rem;
    margin: .75rem 0 .6rem;
    line-height: 1.4;
}
[class*="st-key-finding_reader"] h3.scout-section-heading.findings-heading {
    color: #b65a38;
    background: rgba(182, 90, 56, .12);
}
[class*="st-key-finding_reader"] [data-testid="stButton"] button {
    text-align: left;
    justify-content: flex-start;
    min-height: 3.5rem;
    border-radius: 6px;
    padding: 0.8rem 1rem;
}
[class*="st-key-finding_reader"] [data-testid="stButton"] button[kind="primary"] {
    background: #b65a38;
    border-color: #b65a38;
    color: white;
}
[class*="st-key-additional_finding_"] {
    margin-bottom: 1.25rem;
}
[class*="st-key-additional_finding_"] ul {
    margin: 0;
}
[class*="st-key-additional_finding_"] [data-testid="stButton"] button {
    border: 1px solid var(--scout-accent);
    background: transparent;
    color: inherit;
}
/* Scope to a keyed container: button keys are not CSS classes in all versions. */
[class*="st-key-findings_home_"] [data-testid="stVerticalBlock"] {
    gap: 0.3rem;
}
[class*="st-key-findings_home_"] [data-testid="stButton"] button {
    justify-content: flex-start !important;
    text-align: left !important;
    min-height: 0;
    padding: 0.35rem 0.65rem;
    border: 1px solid rgba(182, 90, 56, 0.22);
    background: rgba(182, 90, 56, 0.035);
    box-shadow: none;
    transition: background-color 150ms ease, border-color 150ms ease;
}
[class*="st-key-findings_home_"] [data-testid="stButton"] button > div {
    flex: 1;
    justify-content: flex-start !important;
    text-align: left !important;
}
[class*="st-key-findings_home_"] [data-testid="stButton"] button p {
    font-size: 1.2rem;
    font-weight: 600;
    text-align: left !important;
}
[class*="st-key-findings_home_"] [data-testid="stButton"] button:hover {
    color: #b65a38;
    background: rgba(182, 90, 56, 0.09);
    border-color: rgba(182, 90, 56, 0.45);
}
[class*="st-key-findings_home_"] [data-testid="stMarkdown"] p {
    margin-bottom: 0.35rem;
}
[class*="st-key-finding_reader"] [data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 10px;
}
@media (max-width: 760px) {
    [class*="st-key-finding_reader"] [data-testid="stHorizontalBlock"] {
        flex-direction: column;
    }
    [class*="st-key-finding_reader"] [data-testid="stColumn"] {
        width: 100% !important;
        flex: 1 1 100% !important;
    }
}
</style>
""")

st.title("AWA Scout")
st.caption("Cultural intelligence and audience discovery")


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

# Ensure tables exist when the app starts.
create_tables()
create_report_table()


# --------------------------------------------------
# DISPLAY HELPERS
# --------------------------------------------------

def save_current_report():
    """Retry persistence independently of the paid research request."""
    try:
        save_report(st.session_state.scout_results)
    except Exception as error:
        st.session_state.scout_save_error = str(error)
    else:
        st.session_state.scout_save_error = None


def display_section_heading(title, findings=False):
    """Render a consistent divider-style report heading."""
    extra_class = " findings-heading" if findings else ""
    st.html(f'<h3 class="scout-section-heading{extra_class}">{escape(str(title))}</h3>')


def display_value(value):
    """Display text, lists, or structured values."""

    if value is None or value == "" or value == []:
        return

    if isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                st.json(item)
            else:
                st.markdown(f"- {item}")

    elif isinstance(value, dict):
        for key, item in value.items():
            st.markdown(f"**{key.replace('_', ' ').title()}**")
            display_value(item)

    else:
        st.write(value)

def display_sources(sources):
    """Display supporting research links."""

    if not sources:
        return

    for source in sources:
        if not isinstance(source, dict):
            continue

        url = source.get("url")
        platform = source.get("platform") or "Source"
        relevance = source.get("relevance")

        if url and url.startswith(("https://", "http://")):
            st.markdown(f"- [{platform}]({url})")

            if relevance:
                st.caption(relevance)

def display_key_figures(figures):
    """Display each figure as a separate card."""
    display_key_figure_cards(figures)


def display_related_products(products):
    st.markdown("#### Related products")
    items = []
    if isinstance(products, list):
        for product in products:
            if not isinstance(product, dict) or not valid_url(product.get("url")):
                continue
            name, description = product.get("name"), product.get("description")
            if not all(isinstance(value, str) and value.strip() for value in (name, description)):
                continue
            items.append(
                f'<li><a href="{escape(product["url"])}" target="_blank" '
                f'rel="noopener noreferrer">{escape(name)}</a> — {escape(description)}</li>'
            )
            if len(items) == 5:
                break
    if items:
        st.html(f"<ul>{''.join(items)}</ul>")
    elif products is None:
        st.caption("This report predates product research. A new Scout run can look for related products.")
    else:
        st.caption("No related products with verified listings were found.")


def display_key_terms(terms):
    """Show sourced dictionary definitions when a report includes them."""
    if not isinstance(terms, list):
        return
    dictionaries = {
        "oed.com": ("Oxford English Dictionary", "/dictionary/"),
        "oxfordlearnersdictionaries.com": ("Oxford Learner’s Dictionaries", "/definition/"),
        "merriam-webster.com": ("Merriam-Webster", "/dictionary/"),
    }
    items = []
    seen = set()
    for entry in terms:
        if not isinstance(entry, dict):
            continue
        term, definition = entry.get("term"), entry.get("definition")
        url = entry.get("source_url")
        if not all(isinstance(value, str) and value.strip() for value in (term, definition)) or not valid_url(url):
            continue
        parsed = urlsplit(url)
        source = dictionaries.get((parsed.hostname or "").removeprefix("www."))
        term_key = term.strip().casefold()
        if not source or not parsed.path.startswith(source[1]) or term_key in seen:
            continue
        seen.add(term_key)
        updated = entry.get("updated")
        date = f" · Updated {escape(updated.strip())}" if isinstance(updated, str) and updated.strip() else ""
        items.append(
            f'<li><strong>{escape(term.strip())}</strong> — {escape(definition.strip())} '
            f'<small><a href="{escape(url)}">{source[0]}</a>{date}</small></li>'
        )
    if items:
        st.markdown("#### Key terms")
        st.html(f"<ul>{''.join(items)}</ul>")


def display_finding(finding, page_key, research_limitations=None):
    """Show a finding page with a menu of its research topics."""

    chapter_key = f"{page_key}_topic"
    if chapter_key not in st.session_state:
        st.session_state[chapter_key] = "history"
    elif st.session_state[chapter_key] == "commercial_potential":
        st.session_state[chapter_key] = "commercial_signals"
    elif st.session_state[chapter_key] == "cultural_significance":
        st.session_state[chapter_key] = "narrative_themes"

    st.subheader(finding.get("name", "Unnamed finding"))
    st.write(finding.get("description", ""))
    if st.session_state[chapter_key] == "history":
        display_key_terms(finding.get("key_terms"))
    evidence = finding.get("evidence_strength") or "Not assessed"
    evidence_colors = {
        "strong": ("#166534", "#dcfce7"),
        "moderate": ("#854d0e", "#fef9c3"),
        "weak": ("#991b1b", "#fee2e2"),
    }
    evidence_label = str(evidence).strip().capitalize()
    color, background = evidence_colors.get(
        evidence_label.casefold(), ("#4b5563", "#f3f4f6")
    )
    st.html(
        f'<div style="display:inline-flex;align-items:center;gap:.5rem;'
        f'padding:.45rem .8rem;border-radius:8px;border-left:4px solid {color};'
        f'background:{background};color:{color};font-size:.95rem">'
        f'<span style="font-weight:400">Evidence strength:</span> '
        f'<strong>{escape(evidence_label)}</strong></div>'
    )

    sections = [
        ("History & context", "history"),
        ("Audience", "audience"),
        ("Engagement", "engagement"),
        ("Cultural momentum", "momentum"),
        ("Key figures", "key_figures"),
        ("Commercial potential", "commercial_signals"),
        ("Relevant communities", "related_communities"),
        ("Narrative themes", "narrative_themes"),
        ("Unverified claims", "unverified_claims"),
        ("Sources", "sources"),
    ]
    menu, reader = st.columns([1, 2.4], gap="large")
    with menu:
        st.caption("RESEARCH CHAPTERS")
        for index, (heading, field) in enumerate(sections, start=1):
            st.button(
                f"{index:02d} · {heading}",
                key=f"{page_key}_topic_{field}",
                type="primary" if st.session_state[chapter_key] == field else "secondary",
                use_container_width=True,
                on_click=select_chapter,
                args=(chapter_key, field),
            )

    with reader:
        with st.container(border=True):
            field = st.session_state[chapter_key]
            heading = dict((field, heading) for heading, field in sections)[field]
            display_section_heading(heading)
            value = finding.get(field)
            if field == "engagement":
                display_engagement_dashboard(finding, key=f"{page_key}_engagement")
            elif field == "momentum":
                display_cultural_momentum(value)
            elif field == "related_communities":
                display_relevant_communities(finding)
            elif field == "commercial_signals":
                display_value(value)
                potential = finding.get("commercial_potential")
                if potential:
                    st.caption(f"**Commercial potential.** {potential}")
                display_related_products(finding.get("related_products"))
            elif field == "narrative_themes":
                significance = finding.get("cultural_significance")
                if significance:
                    display_value(significance)
                st.markdown("#### Narrative themes to explore")
                if value:
                    display_value(value)
                else:
                    st.caption("No narrative themes reported.")
            elif field == "unverified_claims":
                if value:
                    display_value(value)
                else:
                    st.caption("No unverified claims reported.")
                if research_limitations:
                    st.markdown("#### Research limitations")
                    display_value(research_limitations)
            elif not value:
                st.caption("No research reported for this chapter.")
            elif field == "key_figures":
                display_key_figures(value)
            elif field == "sources":
                display_sources(value)
            elif field == "audience":
                display_audience_blocks(finding, key=f"{page_key}_audience")
            else:
                display_value(value)


def display_additional_findings(report, key):
    leads = report.get("additional_findings")
    if not isinstance(leads, list):
        return
    leads = [lead for lead in leads if isinstance(lead, dict)
             and valid_url(lead.get("source_url"))
             and all(isinstance(lead.get(field), str) and lead[field].strip()
                     for field in ("name", "description"))]
    if not leads:
        return
    display_section_heading("Additional findings", findings=True)
    st.caption("Choose a finding to fill in Ask Scout, then select Run Scout to explore it.")
    for index, lead in enumerate(leads):
        name, description = lead["name"], lead["description"]
        request = f"Explore {name} in depth. This is the specific finding to investigate. {description}"
        if report.get("research_request"):
            request += f"\n\nOriginal research question for context: {report['research_request']}"
        with st.container(key=f"additional_finding_{key}_{index}", gap="small"):
            st.html(
                f'<ul><li><strong>{escape(name)}</strong> — {escape(description)} '
                f'<a href="{escape(lead["source_url"])}" target="_blank" '
                'rel="noopener noreferrer">Source</a></li></ul>'
            )
            st.button(f"Explore {name}", key=f"{key}_explore_{index}",
                      on_click=select_chapter, args=("scout_request_input", request))


def display_report(report, context="latest"):
    """Display the findings home or the selected finding page."""

    findings = report.get("findings") or []
    # Separate report and placement identities keep library/latest menus independent.
    identity = hashlib.sha256(
        json.dumps(report, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    selection_key = f"finding_{context}_{identity}"
    if selection_key not in st.session_state:
        st.session_state[selection_key] = None
    selected = st.session_state[selection_key]
    if isinstance(selected, int) and 0 <= selected < len(findings):
        st.button(
            "← Findings",
            key=f"{selection_key}_home",
            on_click=select_chapter,
            args=(selection_key, None),
        )
        display_finding(
            findings[selected],
            page_key=f"{selection_key}_{selected}",
            research_limitations=report.get("research_limitations"),
        )
        display_additional_findings(report, selection_key)
        return

    approach = report.get("research_approach", "Unclassified")
    research_date = report.get("research_date", "")
    if research_date:
        try:
            research_date = datetime.fromisoformat(
                research_date.replace("Z", "+00:00")
            ).strftime("%m-%d-%Y")
        except (ValueError, TypeError, AttributeError):
            research_date = "Date unavailable"
    st.caption(f"Research approach: {approach} | {research_date}")

    if report.get("summary"):
        display_section_heading("Research summary", findings=True)
        st.write(report["summary"])

    display_section_heading(f"Findings: {len(findings)}", findings=True)
    if findings:
        with st.container(key=f"findings_home_{context}_{identity}"):
            for index, finding in enumerate(findings):
                st.button(
                    f"{index + 1:02d} · {finding.get('name', 'Unnamed finding')}",
                    key=f"{selection_key}_open_{index}",
                    use_container_width=True,
                    on_click=select_chapter,
                    args=(selection_key, index),
                )
                st.write(finding.get("description", ""))
    else:
        st.info("This report has no findings.")
        if report.get("research_limitations"):
            with st.expander("Research limitations"):
                display_value(report["research_limitations"])

    display_additional_findings(report, selection_key)



def select_chapter(selection_key, index):
    st.session_state[selection_key] = index


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "scout_results" not in st.session_state:
    st.session_state.scout_results = None

if "scout_request" not in st.session_state:
    st.session_state.scout_request = None

# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

tab_research, tab_library = st.tabs([
    "Ask Scout",
    "Research Library"
])

# --------------------------------------------------
# TAB 1: ASK SCOUT
# --------------------------------------------------

with tab_research:

    st.header("Ask Scout")

    st.write(
        "Discover cultural phenomena, investigate "
        "audience interests, or explore the traction "
        "behind a particular idea."
    )

    research_request = st.text_area(
        "What would you like to explore?",
        key="scout_request_input",
        placeholder=(
            "Find overlooked cultural phenomena "
            "with growing audiences, or investigate "
            "the cultural momentum of a specific idea."
        ),
        height=120
    )

    if st.button("Run Scout", type="primary"):

        if not research_request.strip():
            st.warning(
                "Enter a topic, idea, or research request."
            )

        else:
            # Clear the previous result before a new run.
            st.session_state.scout_results = None
            st.session_state.scout_request = None

            with st.spinner(
                "Scout is researching. This may take a few minutes..."
            ):
                try:
                    # Perform new research.
                    report = run_scout(research_request)

                    # Retain results across Streamlit reruns.
                    st.session_state.scout_results = report
                    st.session_state.scout_request = research_request

                    save_current_report()
                    if not st.session_state.scout_save_error:
                        st.success("Research complete. Report saved to your library.")

                except Exception as error:
                    st.error(
                        f"Scout encountered an error: {error}"
                    )

    # Show latest results.
    if st.session_state.scout_results:
        if st.session_state.get("scout_save_error"):
            st.warning(
                "Research finished, but saving to the library failed. "
                "Your completed report is still available below. "
                "Retry saving without running another search."
            )
            st.caption(f"Save error: {st.session_state.scout_save_error}")
            st.button("Retry saving to library", on_click=save_current_report)
            st.download_button(
                "Download completed report",
                data=json.dumps(st.session_state.scout_results, indent=2, ensure_ascii=False),
                file_name="scout_report.json",
                mime="application/json",
            )

        st.divider()

        st.markdown("## Latest research")

        st.caption(
            st.session_state.scout_request
        )

        with st.container(key="finding_reader_latest"):
            display_report(st.session_state.scout_results)

# --------------------------------------------------
# TAB 2: RESEARCH LIBRARY
# --------------------------------------------------

with tab_library:

    st.header("Research Library")

    reports = get_reports()

    if not reports:
        st.info(
            "No Cultural Intelligence Reports saved yet. "
            "Run Scout to create your first report."
        )

    else:
        approaches = sorted({
            report["research_approach"]
            for report in reports
            if report["research_approach"]
        })

        search_column, approach_column = st.columns([3, 1.5], gap="small")
        with search_column:
            search_term = st.text_input(
                "Search reports",
                placeholder="Search research topics..."
            )
        with approach_column:
            selected_approaches = st.multiselect(
                "Research approach",
                options=approaches,
                default=[],
                placeholder="All approaches"
            )

        filtered = [
            report for report in reports
            if (
                search_term.lower()
                in (
                    (report["research_request"] or "")
                    + " "
                    + (report["summary"] or "")
                ).lower()
            )
            and (
                not selected_approaches
                or report["research_approach"]
                in selected_approaches
            )
        ]

        st.caption(
            f"Showing {len(filtered)} reports"
        )

        for saved_report in filtered:

            title = saved_report["research_request"]

            with st.expander(title):

                report = json.loads(
                    saved_report["report_json"]
                )

                with st.container(key=f"finding_reader_library_{saved_report['id']}"):
                    display_report(report, context=f"library_{saved_report['id']}")
