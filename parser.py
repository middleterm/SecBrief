import html
import re


def clean_content(text):
    """HTML 태그와 불필요한 공백을 정리한다."""
    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_rss_content(entry):
    """RSS 항목에서 사용할 본문을 하나 찾아서 반환한다."""
    content_fields = ["summary", "description", "content"]

    for field in content_fields:
        value = entry.get(field)

        if isinstance(value, list):
            values = value
        else:
            values = [value]

        for item in values:
            if isinstance(item, dict):
                item = item.get("value", "")

            content = clean_content(item or "")
            if content and content != "내용 없음":
                return content

    return ""


def remove_unnecessary_tags(soup):
    """페이지에서 메뉴나 광고처럼 본문이 아닌 태그를 지운다."""
    remove_tags = [
        "script",
        "style",
        "noscript",
        "nav",
        "header",
        "footer",
        "aside",
        "form",
        "iframe",
    ]

    for tag in soup.find_all(remove_tags):
        tag.decompose()

    remove_words = [
        "gnb",
        "lnb",
        "menu",
        "navigation",
        "banner",
        "advert",
        "ads",
        "inquiry",
        "contact",
        "quick",
    ]

    for tag in soup.find_all(True):
        class_name = tag.get("class", [])
        if isinstance(class_name, list):
            class_name = " ".join(class_name)

        tag_id = str(tag.get("id") or "")
        tag_info = (str(class_name) + " " + tag_id).lower()

        for word in remove_words:
            if word in tag_info:
                tag.decompose()
                break


def is_noise_text(text):
    """본문에 넣지 않을 안내 문구인지 확인한다."""
    noise_words = [
        "광고",
        "문의 사항",
        "문의사항",
        "문의처",
        "담당자",
        "전화번호",
        "이메일",
        "저작권",
        "copyright",
        "로그인",
        "회원가입",
        "검색",
        "참고사이트",
        "참고 사이트",
        "작성 :",
        "작성:",
    ]

    for word in noise_words:
        if word.lower() in text.lower():
            return True

    return False


def get_main_area(soup):
    """본문으로 보이는 영역을 순서대로 찾는다."""
    content_area = soup.select_one(".content_html")
    if content_area is not None:
        return content_area

    article_area = soup.find("article")
    if article_area is not None:
        return article_area

    main_area = soup.find("main")
    if main_area is not None:
        return main_area

    return soup


def get_page_lines(soup):
    """페이지 본문을 줄 단위로 나누고 중복을 제거한다."""
    remove_unnecessary_tags(soup)
    page = get_main_area(soup)
    lines = []

    for line in page.get_text("\n").splitlines():
        line = clean_content(line)
        if len(line) < 2:
            continue

        if is_noise_text(line):
            continue

        if line not in lines:
            lines.append(line)

    return lines


def is_section_line(line):
    """KISA 페이지의 다음 본문 구역이 시작됐는지 확인한다."""
    section_words = [
        "개요",
        "설명",
        "영향을 받는 제품",
        "영향받는 제품",
        "해결 방안",
        "해결방법",
        "해결 방법",
        "조치 방법",
    ]
    line = line.strip(" :：-–")

    for word in section_words:
        if line == word:
            return True

    return False


def extract_kisa_content(soup):
    """KISA 페이지에서 구역별 본문과 표 내용을 가져온다."""
    remove_unnecessary_tags(soup)
    content_area = soup.select_one(".content_html")

    if content_area is not None:
        result = []

        for item in content_area.find_all(["p", "table"]):
            if item.name == "p":
                text = clean_content(item.get_text(" "))

                if text and not is_noise_text(text):
                    has_link = "http://" in text or "https://" in text
                    is_table_title = (
                        "영향을 받는 제품" in text and "해결" in text
                    )

                    if not has_link and not is_table_title:
                        result.append(text)
                continue

            table_rows = []
            for row in item.find_all("tr"):
                cells = []
                for cell in row.find_all(["th", "td"]):
                    cell_text = clean_content(cell.get_text(" "))
                    if cell_text:
                        cells.append(cell_text)

                if cells:
                    table_rows.append(" | ".join(cells))

            if table_rows:
                result.append("영향을 받는 제품 및 해결 방안:")
                for table_row in table_rows:
                    result.append(table_row)

        if result:
            return "\n".join(result)

    lines = get_page_lines(soup)
    sections = [
        ("개요", ["개요"]),
        ("설명", ["설명"]),
        ("영향을 받는 제품", ["영향을 받는 제품", "영향받는 제품"]),
        ("해결 방안", ["해결 방안", "해결방법", "해결 방법", "조치 방법"]),
    ]
    result = []

    for section_name, section_labels in sections:
        start_index = -1

        for index, line in enumerate(lines):
            for label in section_labels:
                if label in line:
                    start_index = index
                    break
            if start_index == -1:
                continue
            break

        if start_index == -1:
            continue

        first_line = lines[start_index]
        first_text = first_line
        for label in section_labels:
            first_text = first_text.replace(label, "", 1)
        first_text = first_text.strip(" :：-–")

        section_lines = []
        if first_text and first_text != first_line:
            section_lines.append(first_text)

        next_index = start_index + 1
        while next_index < len(lines):
            if is_section_line(lines[next_index]):
                break
            section_lines.append(lines[next_index])
            next_index += 1

        if section_lines:
            result.append(section_name + ": " + " ".join(section_lines))

    return "\n".join(result)


def extract_general_content(soup):
    """일반 웹페이지에서 읽을 만한 문장 몇 개를 가져온다."""
    lines = get_page_lines(soup)
    paragraphs = []

    for paragraph in soup.find_all("p"):
        text = clean_content(paragraph.get_text(" "))
        if len(text) >= 20 and text not in paragraphs:
            paragraphs.append(text)

    if not paragraphs:
        for block in soup.find_all(["article", "main"]):
            text = clean_content(block.get_text(" "))
            if len(text) >= 20 and text not in paragraphs:
                paragraphs.append(text)

    if not paragraphs:
        paragraphs = lines

    all_text = " ".join(paragraphs)
    sentences = re.split(r"(?<=[.!?。！？])\s+", all_text)
    selected_sentences = []

    for sentence in sentences:
        sentence = clean_content(sentence)
        if len(sentence) < 20:
            continue

        selected_sentences.append(sentence)
        if len(selected_sentences) == 5:
            break

    if selected_sentences:
        return " ".join(selected_sentences)

    return " ".join(paragraphs[:5])
