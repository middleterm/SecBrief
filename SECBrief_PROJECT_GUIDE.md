# SecBrief 프로젝트 가이드

> Python으로 만든 사이버 보안 뉴스 수집·검색·메모 프로그램

이 문서는 현재 프로젝트에 있는 파일과 실제 함수 호출 흐름을 기준으로 작성했다.
이 프로젝트에는 FastAPI의 @app.get() 같은 API 라우트(route)가 없다. 여기서는 함수 호출 관계와 데이터 흐름이라는 표현을 사용한다.

## 1. 프로젝트 목적

SecBrief는 RSS에서 사이버 보안 기사를 가져와 CSV에 저장하고, 사용자가 선택한 관심 분야나 직접 입력한 키워드로 기사를 검색하는 프로그램이다.

- KISA 보호나라와 The Hacker News RSS 수집
- RSS 본문이 부족할 때 원문 HTML에서 본문 수집
- 관심 분야별 기사 필터링
- 키워드별 기사 수 그래프 표시
- 기사별 학습 메모 저장

AI API와 데이터베이스는 사용하지 않고 리스트, 딕셔너리, 함수, 파일 입출력을 중심으로 구현했다.

## 2. 현재 파일 구조

~~~text
kisa-rss/
├─ app.py                         # Streamlit 화면과 전체 실행 흐름
├─ crawler.py                     # RSS 수집과 원문 요청
├─ parser.py                      # RSS·HTML 본문 정리와 추출
├─ recommender.py                 # 관심 분야 필터링과 통계 계산
├─ storage.py                     # CSV/TXT 파일 읽기와 저장
├─ requirements.txt               # 필요한 외부 라이브러리
├─ SECBrief_PROJECT_GUIDE.md      # 프로젝트 설명 문서
├─ data/
│  ├─ articles.csv                # 수집된 기사
│  ├─ keywords.txt                # 사용자 키워드
│  └─ memos.csv                   # 기사별 학습 메모
└─ tests/
   ├─ test_crawler.py             # RSS·본문 수집 테스트
   ├─ test_recommender.py         # 필터링·분류 테스트
   ├─ test_storage.py             # 파일 입출력 테스트
   └─ test_integration.py         # 수집과 필터링 연결 테스트
~~~

## 3. 전체 구조와 데이터 흐름

~~~text
사용자
  ↓
app.py
  ├─ crawler.py      RSS와 원문에서 기사 수집
  │   └─ parser.py   본문 정리·추출
  ├─ storage.py      기사·키워드·메모 파일 저장
  └─ recommender.py  관심 분야 필터링·키워드 통계
~~~

기본 흐름은 RSS 주소 선택 → crawler.fetch_articles() → parser.py에서 본문 정리 → storage.save_articles() → recommender.filter_articles() → app.py 화면 표시 순서다.

## 4. 공통 기사 데이터 형식

기사 하나는 딕셔너리로 저장하고, 여러 기사는 딕셔너리 리스트로 관리한다.

~~~python
article = {
    "title": "기사 제목",
    "link": "https://example.com/article",
    "date": "발행일",
    "content": "기사 본문 또는 요약",
    "source": "KISA 보호나라",
}
~~~

| 키 | 의미 | 값이 없을 때 |
|---|---|---|
| title | 기사 제목 | 제목이 없으면 수집하지 않음 |
| link | 원문 링크이자 중복 판단 기준 | 링크가 없으면 수집하지 않음 |
| date | 발행일 또는 수정일 | 날짜 없음 |
| content | RSS 또는 원문에서 가져온 내용 | 내용 없음 |
| source | RSS 출처 이름 | 기존 저장 기사 또는 알 수 없는 출처 |

CSV의 열 순서는 title, link, date, content, source다. 기존 4열 CSV를 읽으면 기사 내용은 유지하고 source만 기존 저장 기사로 보완한다.

## 5. 파일별 역할

### 5.1 app.py

Streamlit 화면을 만들고 다른 모듈의 함수를 호출하는 중심 파일이다.

- 저장된 기사·키워드·메모 불러오기
- RSS 출처 선택과 기사 수집
- 관심 분야 및 사용자 키워드 필터링
- 기사 목록과 상세 내용 표시
- 키워드별 통계 그래프 표시
- 기사별 학습 메모 작성 및 저장

Streamlit은 버튼을 누를 때마다 app.py를 다시 실행하므로, 유지해야 하는 값은 st.session_state에 저장한다.

| 상태 이름 | 역할 |
|---|---|
| st.session_state.articles | 현재 전체 기사 리스트 |
| st.session_state.keywords | 사용자 키워드 리스트 |
| st.session_state.memos | 기사 링크별 메모 딕셔너리 |
| st.session_state.selected_link | 현재 선택된 기사 링크 |
| st.session_state[memo_key] | 메모 입력창의 현재 내용 |

### 5.2 crawler.py

- feedparser로 RSS를 읽는다.
- RSS_SOURCES에 KISA 보호나라와 The Hacker News의 이름·주소를 보관한다.
- 제목, 링크, 날짜, 본문을 기사 딕셔너리로 만든다.
- 본문은 parser.get_rss_content()를 먼저 확인한다.
- RSS 본문이 없으면 requests와 BeautifulSoup으로 원문을 가져온다.
- KISA 공지는 parser.extract_kisa_content(), 일반 뉴스는 parser.extract_general_content()를 사용한다.

주요 함수:

| 함수 | 역할 |
|---|---|
| fetch_web_content(url, source="") | 원문 HTML에서 본문 추출 |
| refresh_article_contents(articles) | 내용이 없는 기존 기사 재수집 |
| fetch_articles(rss_url, limit=10, source=...) | RSS 기사 목록 수집 |

### 5.3 parser.py

parser.py는 RSS 값과 웹페이지 HTML에서 본문을 정리하고 추출하는 파일이다.

#### 함수 아래의 """ ... """는 무엇인가?

함수 바로 아래에 작성한 """...""" 형태의 문자열을 **독스트링(docstring)**이라고 한다.

독스트링은 함수가 무슨 일을 하는지 설명하는 문서다. 프로그램의 결과로 출력되는 문자열이 아니라, 코드를 읽는 사람에게 함수의 역할을 알려 주는 설명이다.

~~~python
def clean_content(text):
    """HTML 태그와 불필요한 공백을 정리한다."""
    # 함수의 실제 처리 내용
~~~

독스트링에는 보통 함수의 역할, 입력값, 반환값, 필요한 주의사항을 적는다. 모든 한 줄짜리 코드에 반드시 필요한 것은 아니지만, 여러 곳에서 사용하는 함수나 처리 과정이 긴 함수에는 작성하는 것이 좋다. 현재 parser.py에서는 각 함수의 역할을 설명하기 위해 사용하고 있다.

#### parser.py의 함수 목록

| 함수 | 입력 | 반환값 | 역할 |
|---|---|---|---|
| clean_content(text) | 문자열 | 정리된 문자열 | HTML 엔티티·태그·연속 공백 제거 |
| get_rss_content(entry) | RSS 기사 하나 | 본문 또는 빈 문자열 | summary → description → content 순서로 본문 찾기 |
| remove_unnecessary_tags(soup) | BeautifulSoup 객체 | 없음 | 메뉴·광고·스크립트 태그를 직접 삭제 |
| is_noise_text(text) | 문자열 | True 또는 False | 광고·문의·저작권 등 노이즈인지 확인 |
| get_main_area(soup) | BeautifulSoup 객체 | HTML 영역 | .content_html → article → main 순서로 본문 찾기 |
| get_page_lines(soup) | BeautifulSoup 객체 | 문자열 리스트 | 본문을 줄로 나누고 중복·노이즈 제거 |
| is_section_line(line) | 한 줄 문자열 | True 또는 False | KISA 구역 제목인지 확인 |
| extract_kisa_content(soup) | BeautifulSoup 객체 | KISA 본문 문자열 | 문단·표 또는 구역별 본문 추출 |
| extract_general_content(soup) | BeautifulSoup 객체 | 일반 본문 문자열 | 일반 페이지에서 문장 추출 |

#### RSS 본문 처리

~~~text
entry
  ↓
summary 확인
  ↓ 내용이 없으면
description 확인
  ↓ 내용이 없으면
content 확인
  ↓
문자열·리스트·딕셔너리 형태 처리
  ↓
clean_content()로 HTML과 공백 정리
~~~

RSS 라이브러리마다 본문 값의 형태가 다를 수 있다. 그래서 get_rss_content()는 리스트인지 확인하고, 항목이 딕셔너리이면 그 안의 value를 꺼낸다.

#### 웹페이지 정리

1. script, style, nav, header, footer, iframe 등의 태그 삭제
2. class와 id에 menu, banner, advert, contact 등이 들어간 태그 삭제
3. .content_html, article, main 중 본문 영역 선택
4. 광고·문의·저작권 등 노이즈 문구 제거
5. 중복 줄 제거

#### KISA와 일반 페이지 추출

- KISA 페이지는 .content_html 안의 p 태그와 table을 우선 읽는다.
- 표의 셀은 | 기호로 연결한다.
- KISA 구조가 다르면 개요, 설명, 영향을 받는 제품, 해결 방안 구역을 찾아 읽는다.
- 일반 페이지는 20자 이상인 p 태그를 먼저 사용한다.
- 문단이 없으면 article 또는 main 영역을 확인하고, 그래도 없으면 정리된 줄을 사용한다.
- 일반 페이지는 문장 부호로 나눈 뒤 최대 5개 문장을 사용한다.

### 5.4 storage.py

기사·키워드·메모를 CSV와 TXT 파일로 저장하고 불러온다.

| 상수 | 의미 |
|---|---|
| BASE_FOLDER | storage.py가 있는 프로젝트 폴더 |
| DATA_FOLDER | 프로젝트 안의 data 폴더 |
| ARTICLES_FILE | data/articles.csv |
| KEYWORDS_FILE | data/keywords.txt |
| MEMOS_FILE | data/memos.csv |
| ARTICLE_FIELDS | 기사 CSV의 열 이름과 순서 |

| 함수 | 역할 | 반환값 |
|---|---|---|
| load_articles() | CSV에서 기사 읽기 | 기사 딕셔너리 리스트 |
| save_articles(articles) | 링크 중복 확인 후 기사 저장 | 추가·갱신된 기사 수 |
| load_keywords() | TXT에서 키워드 읽기 | 키워드 리스트 |
| save_keywords(keywords) | 중복 제거 후 키워드 저장 | 저장된 리스트 또는 None |
| load_memos() | 메모 CSV 읽기 | {링크: 메모} 딕셔너리 |
| save_memos(memos) | 메모 CSV 저장 | True 또는 False |

save_articles()는 링크가 같으면 새 행을 만들지 않는다. 기존 본문이 내용 없음이고 새 본문이 있으면 기존 기사 내용만 갱신한다.

현재 storage.py에는 data 폴더를 자동으로 만드는 ensure_data_folder() 함수가 없다. 저장 중 파일 문제가 생기면 try/except로 오류를 처리하고 함수에 따라 0, None, False를 반환한다.

### 5.5 recommender.py

CATEGORY_KEYWORDS에 웹 보안, 악성코드, 개인정보, 클라우드 분야의 기본 키워드를 저장한다.

| 함수 | 역할 |
|---|---|
| get_keywords(selected_categories, user_keywords=None) | 분야 키워드와 사용자 키워드를 합치고 중복 제거 |
| filter_articles(articles, selected_categories, user_keywords=None) | 제목·본문에 키워드가 있는 기사만 반환 |
| count_articles_by_keyword(articles, keywords) | 키워드별 일치 기사 수 계산 |

제목과 본문을 합친 검색용 문자열을 searchable_text라고 한다. 소문자로 바꾸기 때문에 영문 대소문자를 구분하지 않는다.

~~~python
searchable_text = (title + " " + content).lower()
~~~

## 6. 주요 함수 호출 관계

~~~text
app.py 시작
  ├─ storage.load_articles()
  ├─ storage.load_keywords()
  └─ storage.load_memos()

기사 수집 버튼
  ├─ crawler.fetch_articles()
  │   ├─ parser.clean_content()
  │   ├─ parser.get_rss_content()
  │   └─ crawler.fetch_web_content()
  │       ├─ parser.extract_kisa_content()
  │       │   ├─ parser.remove_unnecessary_tags()
  │       │   ├─ parser.clean_content()
  │       │   └─ parser.is_noise_text()
  │       └─ parser.extract_general_content()
  ├─ storage.save_articles()
  ├─ crawler.refresh_article_contents()
  └─ storage.load_articles()

기사 필터 영역
  └─ recommender.filter_articles()
      └─ recommender.get_keywords()

기사 통계 영역
  ├─ recommender.get_keywords()
  └─ recommender.count_articles_by_keyword()

메모 저장 버튼
  └─ storage.save_memos()
~~~

## 7. 기능별 실행 순서

### 앱을 처음 실행할 때

~~~text
app.py 실행
  ├─ load_articles() → st.session_state.articles
  ├─ load_keywords() → st.session_state.keywords
  ├─ load_memos()    → st.session_state.memos
  └─ selected_link를 빈 문자열로 초기화
~~~

### 기사 수집 버튼을 눌렀을 때

~~~text
RSS 출처 선택
  ↓
fetch_articles()
  ├─ feedparser.parse()로 RSS 읽기
  ├─ get_rss_content()로 RSS 본문 확인
  └─ 본문이 없으면 fetch_web_content()로 원문 확인
  ↓
save_articles()
  ├─ 링크로 중복 검사
  ├─ 새 기사 추가
  └─ 기존 본문이 비어 있으면 본문 갱신
  ↓
refresh_article_contents()
  ↓
load_articles()로 최신 CSV 내용을 화면에 반영
~~~

### 기사 검색

~~~text
선택 분야 + 사용자 키워드
  ↓
get_keywords()
  ↓
filter_articles()
  ├─ 제목과 본문을 searchable_text로 결합
  ├─ 소문자로 변환
  └─ 키워드가 하나라도 있으면 결과에 추가
~~~

### 메모 저장

~~~text
현재 기사 link 확인
  ↓
memo_key 생성
  ↓
st.text_area에 메모 입력
  ↓
st.session_state.memos[기사 link]에 저장
  ↓
save_memos()
  ↓
data/memos.csv에 link, memo 형태로 저장
~~~

## 8. 실행 방법

~~~bash
pip install -r requirements.txt
streamlit run app.py
~~~

브라우저에서 RSS 출처를 선택한 뒤 RSS 기사 수집 버튼을 누르면 기사가 data/articles.csv에 저장된다.

## 9. 테스트 실행

~~~bash
python -m unittest discover -s tests -v
~~~

테스트에서는 실제 RSS 대신 가짜 RSS 데이터와 unittest.mock을 사용한다. 주요 확인 내용은 RSS 누락 항목 처리, 원문 수집, KISA 문단·표 추출, 기사 필터링, CSV 중복 방지, 키워드·메모 저장, 수집과 필터링의 연결이다.

## 10. requirements.txt

~~~text
feedparser
streamlit
matplotlib
requests
beautifulsoup4
~~~

## 11. 발표용 구현 원칙

- 기사 하나는 딕셔너리, 여러 기사는 리스트로 관리한다.
- link를 기사 중복 판단과 메모 연결의 기준으로 사용한다.
- crawler.py는 가져오는 일, parser.py는 정리하는 일, storage.py는 저장하는 일, recommender.py는 검색하는 일을 담당한다.
- app.py는 각 모듈의 함수를 호출하고 화면에 결과를 보여 준다.
- 함수 바로 아래의 """..."""는 함수의 역할을 설명하는 독스트링(docstring)이다.
- 일반 주석(#)은 코드만 보고 바로 알기 어려운 처리 이유를 적을 때 사용한다.
- 이 프로젝트에는 API 라우트가 없고 app.py에서 모듈의 함수를 호출하는 구조다.
- AI 요약, 회원가입, 데이터베이스, 머신러닝 분류, 실시간 알림, 서버 배포는 구현 범위에 포함하지 않는다.
