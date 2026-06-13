from __future__ import annotations

import streamlit as st

from strapi_api import StrapiApi


st.set_page_config(page_title="YZ Destekli Gezi Rehberi", page_icon=None, layout="wide")


@st.cache_data(ttl=30)
def load_cities(locale: str) -> list[dict]:
    return StrapiApi().get_cities(locale)


@st.cache_data(ttl=30)
def load_places(city_document_id: str, locale: str) -> list[dict]:
    return StrapiApi().get_places(city_document_id, locale)


def default_city_document_id(cities: list[dict]) -> str:
    selected_document_id = st.session_state.get("selected_city_document_id")
    city_document_ids = [city["documentId"] for city in cities]

    if selected_document_id in city_document_ids:
        return selected_document_id

    for city in cities:
        country = (city.get("country") or "").casefold()
        if country not in {"turkiye", "turkey", "türkiye"}:
            return city["documentId"]

    return city_document_ids[0]


def main() -> None:
    st.markdown(
        """
        <style>
          .block-container { padding-top: 2rem; max-width: 1180px; }
          [data-testid="stSidebar"] { min-width: 260px; }
          [data-testid="stImage"] img {
            aspect-ratio: 16 / 10;
            object-fit: cover;
            border-radius: 8px;
            border: 1px solid rgba(148, 163, 184, 0.35);
          }
          div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 8px;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
          }
          .rating-pill {
            display: inline-block;
            min-width: 2.5rem;
            text-align: center;
            border-radius: 999px;
            background: #eef6ff;
            color: #075985;
            font-weight: 700;
            padding: 0.18rem 0.5rem;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("Gezi Rehberi")

    locale = st.sidebar.radio("Dil", options=["tr", "en"], format_func=lambda value: "TR" if value == "tr" else "EN")

    try:
        api = StrapiApi()
        cities = load_cities(locale)
    except Exception as exc:
        st.error(f"Strapi baglantisi kurulamadi: {exc}")
        return

    if not cities:
        st.warning("Kayitli sehir bulunamadi. Once otomasyon scriptini calistirin.")
        return

    city_by_document_id = {city["documentId"]: city for city in cities}
    city_document_ids = list(city_by_document_id.keys())
    default_document_id = default_city_document_id(cities)

    if st.session_state.get("selected_city_document_id") not in city_document_ids:
        st.session_state.pop("selected_city_document_id", None)

    selected_document_id = st.sidebar.selectbox(
        "Sehir",
        city_document_ids,
        index=city_document_ids.index(default_document_id),
        format_func=lambda document_id: (
            f"{city_by_document_id[document_id].get('name', 'Sehir')} - "
            f"{city_by_document_id[document_id].get('country', '')}"
        ),
        key="selected_city_document_id",
    )
    city = city_by_document_id[selected_document_id]

    with st.container(border=True):
        st.subheader(city.get("name", "Sehir"))
        st.write(city.get("shortInfo", ""))

    try:
        places = load_places(city["documentId"], locale)
    except Exception as exc:
        st.error(f"Mekanlar yuklenemedi: {exc}")
        return

    if not places:
        st.info("Bu sehir icin mekan kaydi bulunamadi.")
        return

    for row_start in range(0, len(places), 2):
        columns = st.columns(2)
        for column, place in zip(columns, places[row_start : row_start + 2]):
            image_url = api.media_url(place.get("coverImage"))
            with column:
                with st.container(border=True):
                    if image_url:
                        st.image(image_url, use_container_width=True)

                    title_col, rating_col = st.columns([4, 1])
                    title_col.markdown(f"#### {place.get('name', 'Mekan')}")
                    rating_col.markdown(
                        f"<span class='rating-pill'>{place.get('rating', '-')}</span>",
                        unsafe_allow_html=True,
                    )
                    st.write(place.get("description", ""))


if __name__ == "__main__":
    main()
