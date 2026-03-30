# from __future__ import annotations

# import json
# import os
# import re
# from datetime import datetime
# from typing import Any
# from urllib.parse import urljoin, quote_plus
# from uuid import uuid4

# import requests
# from bs4 import BeautifulSoup

# from schemas import DatasetMeta, PolicyEvent, ScenarioCandidate
# from storage import FileBackend


# REQUEST_TIMEOUT = 20
# USER_AGENT = (
#     "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
#     "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
# )

# DATASET_KEYWORDS = [
#     "임상검사",
#     "검사",
#     "건강검진",
#     "감염병 통계",
#     "질병 통계",
#     "진단검사",
# ]

# POLICY_KEYWORDS = [
#     "임상검사",
#     "검사수가",
#     "건강검진",
#     "진단검사",
#     "보험급여",
#     "선별급여",
#     "감염병 검사",
#     "검사 기준",
# ]

# POLICY_DOMAINS = [
#     "mohw.go.kr",
#     "kdca.go.kr",
#     "hira.or.kr",
# ]

# DATASET_DOMAIN = "data.go.kr"


# def _now_iso() -> str:
#     return datetime.now().isoformat()


# def _today_str() -> str:
#     return datetime.now().strftime("%Y-%m-%d")


# def _backend() -> FileBackend:
#     return FileBackend("outputs")


# def _safe_get_run_id(state: dict[str, Any]) -> str:
#     run_id = state.get("run_id")
#     if not run_id:
#         run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
#         state["run_id"] = run_id
#     return run_id


# def _write_stage_output(stage_dir: str, filename: str, state: dict[str, Any], data: Any) -> str:
#     backend = _backend()
#     run_id = _safe_get_run_id(state)
#     path = f"{stage_dir}/{run_id}/{filename}"
#     backend.write_json(path, data)
#     return path


# def _write_stage_text(stage_dir: str, filename: str, state: dict[str, Any], text: str) -> str:
#     backend = _backend()
#     run_id = _safe_get_run_id(state)
#     path = f"{stage_dir}/{run_id}/{filename}"
#     backend.write_text(path, text)
#     return path


# def _session() -> requests.Session:
#     s = requests.Session()
#     s.headers.update({"User-Agent": USER_AGENT})
#     return s


# def _clean_text(text: str | None) -> str:
#     if not text:
#         return ""
#     return re.sub(r"\s+", " ", text).strip()


# def _extract_date(text: str) -> str | None:
#     if not text:
#         return None

#     patterns = [
#         r"(20\d{2}[.-]\d{1,2}[.-]\d{1,2})",
#         r"(20\d{2}/\d{1,2}/\d{1,2})",
#         r"(20\d{2}년\s*\d{1,2}월\s*\d{1,2}일)",
#     ]
#     for pattern in patterns:
#         m = re.search(pattern, text)
#         if m:
#             raw = m.group(1)
#             raw = raw.replace("년", "-").replace("월", "-").replace("일", "")
#             raw = raw.replace(".", "-").replace("/", "-")
#             raw = re.sub(r"\s+", "", raw)
#             parts = raw.split("-")
#             if len(parts) == 3:
#                 try:
#                     return f"{int(parts[0]):04d}-{int(parts[1]):02d}-{int(parts[2]):02d}"
#                 except ValueError:
#                     return raw
#             return raw
#     return None


# def _keyword_tags_from_text(text: str) -> list[str]:
#     text = text or ""
#     candidates = [
#         "임상검사",
#         "검사수가",
#         "건강검진",
#         "질병통계",
#         "감염병",
#         "진단검사",
#         "보험급여",
#         "선별급여",
#         "수탁기관",
#         "검사수요",
#     ]
#     return [k for k in candidates if k in text]


# def _relevance_note_for_dataset(text: str) -> str:
#     tags = _keyword_tags_from_text(text)
#     if not tags:
#         return "임상검사/수탁기업 관점에서 추가 검토 필요"
#     return f"관련 키워드: {', '.join(tags)}. 임상검사/수탁기업 분석 후보로 활용 가능"


# def _affected_area_for_policy(text: str) -> list[str]:
#     area = []
#     mapping = {
#         "검사수가": ["검사수가", "보험급여"],
#         "수가": ["검사수가", "보험급여"],
#         "보험급여": ["보험급여"],
#         "선별급여": ["선별급여", "보험급여"],
#         "건강검진": ["건강검진", "검사수요"],
#         "검진": ["건강검진", "검사수요"],
#         "감염병": ["감염병 검사", "검사수요"],
#         "임상검사": ["임상검사", "수탁기관"],
#         "진단검사": ["임상검사", "수탁기관"],
#         "검사 기준": ["임상검사", "검사기준"],
#     }
#     for key, vals in mapping.items():
#         if key in text:
#             area.extend(vals)
#     # 중복 제거
#     seen = set()
#     out = []
#     for x in area:
#         if x not in seen:
#             seen.add(x)
#             out.append(x)
#     return out or ["임상검사", "수탁기관"]


# def _impact_direction(text: str) -> str:
#     positive_signals = ["확대", "강화", "증가", "도입", "개편", "지원"]
#     negative_signals = ["축소", "삭감", "제한", "감소", "조정"]
#     pos = any(k in text for k in positive_signals)
#     neg = any(k in text for k in negative_signals)
#     if pos and neg:
#         return "mixed"
#     if pos:
#         return "increase"
#     if neg:
#         return "decrease"
#     return "unknown"


# def _dedupe_by_url(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
#     seen = set()
#     result = []
#     for item in items:
#         url = item.get("source_url")
#         if not url or url in seen:
#             continue
#         seen.add(url)
#         result.append(item)
#     return result


# def _dedupe_by_title(items: list[dict[str, Any]], title_key: str) -> list[dict[str, Any]]:
#     seen = set()
#     result = []
#     for item in items:
#         title = _clean_text(item.get(title_key, "")).lower()
#         if not title or title in seen:
#             continue
#         seen.add(title)
#         result.append(item)
#     return result


# def _try_tavily_search(query: str, include_domains: list[str], max_results: int = 8) -> list[dict[str, Any]]:
#     api_key = os.getenv("TAVILY_API_KEY")
#     if not api_key:
#         return []

#     try:
#         from tavily import TavilyClient

#         client = TavilyClient(api_key=api_key)
#         response = client.search(
#             query=query,
#             include_domains=include_domains,
#             search_depth="advanced",
#             max_results=max_results,
#             include_raw_content=False,
#         )
#         return response.get("results", []) or []
#     except Exception:
#         return []


# def _crawl_data_portal_direct(keywords: list[str], limit: int = 12) -> list[dict[str, Any]]:
#     """
#     data.go.kr 검색 결과 페이지 직접 파싱 fallback
#     사이트 구조가 변하면 selector를 조금 손봐야 할 수 있습니다.
#     """
#     session = _session()
#     items: list[dict[str, Any]] = []

#     for keyword in keywords:
#         try:
#             url = (
#                 "https://www.data.go.kr/tcs/dss/selectDataSetList.do"
#                 f"?keyword={quote_plus(keyword)}"
#             )
#             res = session.get(url, timeout=REQUEST_TIMEOUT)
#             res.raise_for_status()
#             soup = BeautifulSoup(res.text, "lxml")

#             links = soup.select('a[href*="selectDataSetView.do"]')
#             for a in links:
#                 title = _clean_text(a.get_text(" ", strip=True))
#                 href = a.get("href", "")
#                 full_url = urljoin("https://www.data.go.kr", href)

#                 container = a.parent
#                 container_text = _clean_text(container.get_text(" ", strip=True)) if container else title
#                 dataset = DatasetMeta(
#                     dataset_id=str(uuid4()),
#                     name=title or f"data.go.kr search result: {keyword}",
#                     provider="공공데이터포털",
#                     description=container_text[:500],
#                     period=None,
#                     file_format=None,
#                     source_url=full_url,
#                     collected_at=_now_iso(),
#                     relevance_note=_relevance_note_for_dataset(container_text),
#                     keywords=_keyword_tags_from_text(f"{title} {container_text}") or [keyword],
#                 )
#                 items.append(dataset.model_dump())
#                 if len(items) >= limit:
#                     break

#             if len(items) >= limit:
#                 break
#         except Exception:
#             continue

#     items = _dedupe_by_url(items)
#     items = _dedupe_by_title(items, "name")
#     return items[:limit]


# def _crawl_policy_list_page(
#     base_url: str,
#     page_url: str,
#     source_org: str,
#     keyword_filters: list[str],
#     limit: int = 8,
# ) -> list[dict[str, Any]]:
#     session = _session()
#     items: list[dict[str, Any]] = []

#     try:
#         res = session.get(page_url, timeout=REQUEST_TIMEOUT)
#         res.raise_for_status()
#         soup = BeautifulSoup(res.text, "lxml")

#         links = soup.select("a[href]")
#         for a in links:
#             text = _clean_text(a.get_text(" ", strip=True))
#             href = a.get("href", "")
#             if not text or len(text) < 6:
#                 continue

#             if not any(k in text for k in keyword_filters):
#                 continue

#             full_url = urljoin(base_url, href)
#             surrounding = a.find_parent(["tr", "li", "div"])
#             surrounding_text = _clean_text(surrounding.get_text(" ", strip=True)) if surrounding else text

#             published_at = _extract_date(surrounding_text) or _today_str()

#             item = PolicyEvent(
#                 policy_id=str(uuid4()),
#                 policy_name=text,
#                 source_org=source_org,
#                 published_at=published_at,
#                 source_url=full_url,
#                 summary=surrounding_text[:700],
#                 affected_area=_affected_area_for_policy(f"{text} {surrounding_text}"),
#                 impact_direction=_impact_direction(f"{text} {surrounding_text}"),
#                 linked_dataset_candidates=[],
#             )
#             items.append(item.model_dump())
#             if len(items) >= limit:
#                 break
#     except Exception:
#         return []

#     items = _dedupe_by_url(items)
#     items = _dedupe_by_title(items, "policy_name")
#     return items[:limit]


# def collect_data_catalogs(state: dict[str, Any]) -> dict[str, Any]:
#     """
#     임상검사/수탁기업 관련 데이터 카탈로그를 실제 웹에서 수집한다.
#     우선순위:
#     1) Tavily + data.go.kr 공식 도메인 검색
#     2) data.go.kr 직접 검색 페이지 파싱 fallback
#     """
#     datasets: list[dict[str, Any]] = []

#     # 1. Tavily 사용 가능 시 공식 도메인 검색
#     for keyword in DATASET_KEYWORDS:
#         tavily_results = _try_tavily_search(
#             query=f"{keyword} 공공데이터 site:{DATASET_DOMAIN}",
#             include_domains=[DATASET_DOMAIN],
#             max_results=6,
#         )
#         for r in tavily_results:
#             title = _clean_text(r.get("title", ""))
#             content = _clean_text(r.get("content", ""))
#             url = r.get("url", "")
#             if not url or not title:
#                 continue

#             datasets.append(
#                 DatasetMeta(
#                     dataset_id=str(uuid4()),
#                     name=title,
#                     provider="공공데이터포털",
#                     description=content[:700],
#                     period=None,
#                     file_format=None,
#                     source_url=url,
#                     collected_at=_now_iso(),
#                     relevance_note=_relevance_note_for_dataset(f"{title} {content}"),
#                     keywords=_keyword_tags_from_text(f"{title} {content}") or [keyword],
#                 ).model_dump()
#             )

#     datasets = _dedupe_by_url(datasets)
#     datasets = _dedupe_by_title(datasets, "name")

#     # 2. Fallback: 직접 크롤링
#     if len(datasets) < 5:
#         crawled = _crawl_data_portal_direct(DATASET_KEYWORDS, limit=12)
#         combined = datasets + crawled
#         combined = _dedupe_by_url(combined)
#         combined = _dedupe_by_title(combined, "name")
#         datasets = combined

#     # 3. 너무 일반적인 데이터는 간단 필터링
#     filtered = []
#     for d in datasets:
#         hay = f"{d.get('name', '')} {d.get('description', '')}"
#         if any(k in hay for k in ["검사", "검진", "질병", "감염병", "진단", "의료"]):
#             filtered.append(d)

#     datasets = filtered[:12]

#     state["catalogs"] = datasets
#     output_path = _write_stage_output("datasets", "catalogs.json", state, datasets)

#     return {
#         "catalog_count": len(datasets),
#         "catalogs": datasets,
#         "saved_path": output_path,
#     }


# def collect_policy_events(state: dict[str, Any]) -> dict[str, Any]:
#     """
#     임상검사/수탁기업 영향 가능성이 있는 정책/고시/보도자료를 실제 웹에서 수집한다.
#     우선순위:
#     1) Tavily + 공식 도메인 검색
#     2) 공식 사이트 목록 페이지 직접 파싱 fallback
#     """
#     policies: list[dict[str, Any]] = []

#     # 1. Tavily 사용 가능 시 공식 도메인 검색
#     for keyword in POLICY_KEYWORDS:
#         tavily_results = _try_tavily_search(
#             query=f"{keyword} 정책 고시 보도자료 site:mohw.go.kr OR site:kdca.go.kr OR site:hira.or.kr",
#             include_domains=POLICY_DOMAINS,
#             max_results=8,
#         )

#         for r in tavily_results:
#             title = _clean_text(r.get("title", ""))
#             content = _clean_text(r.get("content", ""))
#             url = r.get("url", "")

#             if not url or not title:
#                 continue

#             source_org = "공식기관"
#             if "mohw.go.kr" in url:
#                 source_org = "보건복지부"
#             elif "kdca.go.kr" in url:
#                 source_org = "질병관리청"
#             elif "hira.or.kr" in url:
#                 source_org = "건강보험심사평가원"

#             policies.append(
#                 PolicyEvent(
#                     policy_id=str(uuid4()),
#                     policy_name=title,
#                     source_org=source_org,
#                     published_at=_extract_date(f"{title} {content}") or _today_str(),
#                     source_url=url,
#                     summary=content[:700] or title,
#                     affected_area=_affected_area_for_policy(f"{title} {content}"),
#                     impact_direction=_impact_direction(f"{title} {content}"),
#                     linked_dataset_candidates=[],
#                 ).model_dump()
#             )

#     policies = _dedupe_by_url(policies)
#     policies = _dedupe_by_title(policies, "policy_name")

#     # 2. Fallback: 목록 페이지 크롤링
#     if len(policies) < 5:
#         fallback_pages = [
#             (
#                 "https://www.mohw.go.kr",
#                 "https://www.mohw.go.kr/react/jb/sjb030301ls.jsp",
#                 "보건복지부",
#             ),
#             (
#                 "https://www.kdca.go.kr",
#                 "https://www.kdca.go.kr/board/board.es?mid=a20501010000&bid=0015",
#                 "질병관리청",
#             ),
#             (
#                 "https://www.hira.or.kr",
#                 "https://www.hira.or.kr/bbsDummy.do?pgmid=HIRAA020002000100",
#                 "건강보험심사평가원",
#             ),
#         ]

#         crawled: list[dict[str, Any]] = []
#         for base_url, page_url, org in fallback_pages:
#             crawled.extend(
#                 _crawl_policy_list_page(
#                     base_url=base_url,
#                     page_url=page_url,
#                     source_org=org,
#                     keyword_filters=POLICY_KEYWORDS,
#                     limit=6,
#                 )
#             )

#         combined = policies + crawled
#         combined = _dedupe_by_url(combined)
#         combined = _dedupe_by_title(combined, "policy_name")
#         policies = combined

#     # 3. 너무 일반적인 항목 제거
#     filtered = []
#     for p in policies:
#         hay = f"{p.get('policy_name', '')} {p.get('summary', '')}"
#         if any(
#             k in hay
#             for k in ["검사", "검진", "수가", "급여", "진단", "감염병", "보험", "임상"]
#         ):
#             filtered.append(p)

#     policies = filtered[:15]

#     state["policies"] = policies
#     output_path = _write_stage_output("policies", "policies.json", state, policies)

#     return {
#         "policy_count": len(policies),
#         "policies": policies,
#         "saved_path": output_path,
#     }


# def generate_scenarios(state: dict[str, Any]) -> dict[str, Any]:
#     """
#     수집된 데이터 카탈로그와 정책 이벤트를 연결해 시나리오 후보를 만든다.
#     현재 1차에서는 규칙 기반으로 생성한다.
#     """
#     catalogs = state.get("catalogs", [])
#     policies = state.get("policies", [])

#     if not catalogs or not policies:
#         raise ValueError("catalogs와 policies가 먼저 준비되어야 합니다.")

#     scenarios: list[dict[str, Any]] = []

#     def score_pair(policy: dict[str, Any], dataset: dict[str, Any]) -> float:
#         score = 0.35

#         policy_text = " ".join(
#             [
#                 policy.get("policy_name", ""),
#                 policy.get("summary", ""),
#                 " ".join(policy.get("affected_area", [])),
#             ]
#         )
#         dataset_text = " ".join(
#             [
#                 dataset.get("name", ""),
#                 dataset.get("description", ""),
#                 " ".join(dataset.get("keywords", [])),
#                 dataset.get("relevance_note", ""),
#             ]
#         )

#         overlap_terms = ["검사", "검진", "감염병", "질병", "수가", "보험", "진단", "의료"]
#         overlap_count = sum(1 for t in overlap_terms if t in policy_text and t in dataset_text)
#         score += overlap_count * 0.08

#         if "검사수가" in policy_text:
#             score += 0.15
#         if "건강검진" in policy_text or "검진" in policy_text:
#             score += 0.12
#         if "감염병" in policy_text and "감염병" in dataset_text:
#             score += 0.10
#         if "수탁기관" in policy_text or "임상검사" in policy_text:
#             score += 0.10

#         return min(score, 0.99)

#     for policy in policies:
#         for dataset in catalogs:
#             score = score_pair(policy, dataset)
#             if score < 0.45:
#                 continue

#             policy_title = policy.get("policy_name", "")
#             dataset_name = dataset.get("name", "")

#             if "검사수가" in " ".join(policy.get("affected_area", [])) or "수가" in policy_title:
#                 title = "검사수가 조정이 특정 검사군 수익성에 미치는 영향"
#                 question = "최근 검사수가/급여 정책 변화가 수탁검사 기업의 수익성 구조에 어떤 변화를 줄 수 있는가?"
#                 expected_value = "수익성 민감 검사군 탐색"
#             elif "건강검진" in " ".join(policy.get("affected_area", [])) or "검진" in policy_title:
#                 title = "건강검진 정책 변화가 민간 수탁검사 수요에 미치는 영향"
#                 question = "검진 제도 변화가 검사량, 외주검사 수요, 기업 매출 기회로 이어질 수 있는가?"
#                 expected_value = "검진 연계 수요 변화 파악"
#             elif "감염병" in policy_title or "감염병" in policy.get("summary", ""):
#                 title = "감염병 정책 변화와 검사 수요 급증 가능성 분석"
#                 question = "감염병 관련 정책/유행 정보가 특정 진단검사 수요 변화로 연결될 수 있는가?"
#                 expected_value = "감염병 연계 검사수요 탐색"
#             else:
#                 title = f"{policy_title}와(과) {dataset_name}를 연결한 수탁기업 영향 분석"
#                 question = "정책 변화가 검사 수요, 검사 포트폴리오, 수탁기관 운영에 어떤 영향을 줄 수 있는가?"
#                 expected_value = "정책-데이터 연결 기반 기회/위험 탐색"

#             scenario = ScenarioCandidate(
#                 scenario_id=str(uuid4()),
#                 title=title,
#                 question=question,
#                 rationale=(
#                     f"정책 '{policy_title}' 와(과) 데이터 '{dataset_name}' 사이에 "
#                     "임상검사/수탁기업 관점의 연결 가능성이 확인됨"
#                 ),
#                 related_datasets=[dataset.get("dataset_id")],
#                 related_policies=[policy.get("policy_id")],
#                 expected_value=expected_value,
#                 feasibility="high" if score >= 0.70 else "medium",
#                 priority_score=round(score, 3),
#             )
#             scenarios.append(scenario.model_dump())

#     # 중복 시나리오 제거
#     unique = []
#     seen = set()
#     for s in sorted(scenarios, key=lambda x: x.get("priority_score", 0), reverse=True):
#         key = (s["title"], tuple(s["related_datasets"]), tuple(s["related_policies"]))
#         if key in seen:
#             continue
#         seen.add(key)
#         unique.append(s)

#     scenarios = unique[:5]

#     state["scenarios"] = scenarios
#     output_path = _write_stage_output("scenarios", "scenarios.json", state, scenarios)

#     return {
#         "scenario_count": len(scenarios),
#         "scenarios": scenarios,
#         "saved_path": output_path,
#     }


# def run_simple_analysis(state: dict[str, Any], selected_scenario_id: str) -> dict[str, Any]:
#     """
#     우선순위가 가장 높은 시나리오 1개를 간단 분석한다.
#     selected 객체를 새로 만들지 않고 state의 scenarios에서 찾는다.
#     """
#     scenarios = state.get("scenarios", [])
#     catalogs = state.get("catalogs", [])
#     policies = state.get("policies", [])

#     if not scenarios:
#         raise ValueError("scenarios가 먼저 준비되어야 합니다.")

#     selected = next((s for s in scenarios if s["scenario_id"] == selected_scenario_id), None)
#     if selected is None:
#         raise ValueError(f"selected_scenario_id={selected_scenario_id} 에 해당하는 시나리오를 찾을 수 없습니다.")

#     related_dataset_ids = set(selected.get("related_datasets", []))
#     related_policy_ids = set(selected.get("related_policies", []))

#     related_datasets = [c for c in catalogs if c.get("dataset_id") in related_dataset_ids]
#     related_policies = [p for p in policies if p.get("policy_id") in related_policy_ids]

#     dataset_names = [d.get("name", "") for d in related_datasets]
#     policy_names = [p.get("policy_name", "") for p in related_policies]

#     priority_score = selected.get("priority_score", 0)

#     if priority_score >= 0.80:
#         risk_level = "high-opportunity"
#     elif priority_score >= 0.60:
#         risk_level = "watch"
#     else:
#         risk_level = "exploratory"

#     analysis = {
#         "analysis_id": str(uuid4()),
#         "scenario_id": selected_scenario_id,
#         "title": selected.get("title"),
#         "summary": (
#             f"선택된 시나리오 '{selected.get('title')}' 는(은) 정책 변화와 데이터 연결 강도가 "
#             f"{priority_score} 수준으로 평가되어 1차 검토 가치가 높습니다."
#         ),
#         "insight": (
#             "정책 변화는 검사량, 급여 구조, 검진 운영 방식, 감염병 대응 수요를 통해 "
#             "수탁기업의 검사 포트폴리오와 매출 기회/위험에 영향을 줄 수 있습니다."
#         ),
#         "linked_policy_names": policy_names,
#         "linked_dataset_names": dataset_names,
#         "priority_score": priority_score,
#         "signal_level": risk_level,
#         "recommended_next_steps": [
#             "관련 원시 데이터 파일/표 확보",
#             "정책 시행 전후 시계열 비교",
#             "영향 가능 검사군 분류",
#             "수탁기업 관점 KPI(검사량, 단가, 매출) 가설 수립",
#         ],
#         "analyzed_at": _now_iso(),
#     }

#     analyses = state.get("analyses", [])
#     analyses.append(analysis)
#     state["analyses"] = analyses

#     output_path = _write_stage_output("reports", "analysis.json", state, analysis)

#     return {
#         "analysis": analysis,
#         "saved_path": output_path,
#     }


# def save_report(state: dict[str, Any]) -> dict[str, Any]:
#     """
#     지금까지 수집/생성/분석한 결과를 JSON + Markdown 보고서로 저장한다.
#     """
#     run_id = _safe_get_run_id(state)
#     catalogs = state.get("catalogs", [])
#     policies = state.get("policies", [])
#     scenarios = state.get("scenarios", [])
#     analyses = state.get("analyses", [])

#     report_json = {
#         "run_id": run_id,
#         "generated_at": _now_iso(),
#         "catalog_count": len(catalogs),
#         "policy_count": len(policies),
#         "scenario_count": len(scenarios),
#         "analysis_count": len(analyses),
#         "catalogs": catalogs,
#         "policies": policies,
#         "scenarios": scenarios,
#         "analyses": analyses,
#     }

#     top_analysis = analyses[-1] if analyses else None

#     md_lines = [
#         f"# 임상검사/수탁기업 영향 분석 보고서",
#         "",
#         f"- run_id: {run_id}",
#         f"- 생성시각: {_now_iso()}",
#         f"- 데이터 카탈로그 수: {len(catalogs)}",
#         f"- 정책 이벤트 수: {len(policies)}",
#         f"- 시나리오 수: {len(scenarios)}",
#         f"- 분석 결과 수: {len(analyses)}",
#         "",
#         "## 1. 수집된 데이터 카탈로그",
#         "",
#     ]

#     if catalogs:
#         for c in catalogs:
#             md_lines.extend(
#                 [
#                     f"### {c.get('name', '')}",
#                     f"- 기관: {c.get('provider', '')}",
#                     f"- URL: {c.get('source_url', '')}",
#                     f"- 설명: {c.get('description', '')}",
#                     f"- 관련성 메모: {c.get('relevance_note', '')}",
#                     "",
#                 ]
#             )
#     else:
#         md_lines.append("- 수집 결과 없음\n")

#     md_lines.extend(
#         [
#             "## 2. 수집된 정책 이벤트",
#             "",
#         ]
#     )

#     if policies:
#         for p in policies:
#             md_lines.extend(
#                 [
#                     f"### {p.get('policy_name', '')}",
#                     f"- 기관: {p.get('source_org', '')}",
#                     f"- 일자: {p.get('published_at', '')}",
#                     f"- URL: {p.get('source_url', '')}",
#                     f"- 요약: {p.get('summary', '')}",
#                     f"- 영향영역: {', '.join(p.get('affected_area', []))}",
#                     "",
#                 ]
#             )
#     else:
#         md_lines.append("- 수집 결과 없음\n")

#     md_lines.extend(
#         [
#             "## 3. 생성된 시나리오",
#             "",
#         ]
#     )

#     if scenarios:
#         for s in scenarios:
#             md_lines.extend(
#                 [
#                     f"### {s.get('title', '')}",
#                     f"- 질문: {s.get('question', '')}",
#                     f"- 근거: {s.get('rationale', '')}",
#                     f"- 기대가치: {s.get('expected_value', '')}",
#                     f"- 실행가능성: {s.get('feasibility', '')}",
#                     f"- 우선순위 점수: {s.get('priority_score', '')}",
#                     "",
#                 ]
#             )
#     else:
#         md_lines.append("- 시나리오 없음\n")

#     md_lines.extend(
#         [
#             "## 4. 선택 시나리오 분석",
#             "",
#         ]
#     )

#     if top_analysis:
#         md_lines.extend(
#             [
#                 f"### {top_analysis.get('title', '')}",
#                 f"- 요약: {top_analysis.get('summary', '')}",
#                 f"- 인사이트: {top_analysis.get('insight', '')}",
#                 f"- 관련 정책: {', '.join(top_analysis.get('linked_policy_names', []))}",
#                 f"- 관련 데이터: {', '.join(top_analysis.get('linked_dataset_names', []))}",
#                 f"- 신호 수준: {top_analysis.get('signal_level', '')}",
#                 "",
#                 "#### 다음 단계",
#                 *[f"- {x}" for x in top_analysis.get("recommended_next_steps", [])],
#                 "",
#             ]
#         )
#     else:
#         md_lines.append("- 분석 결과 없음\n")

#     report_json_path = _write_stage_output("reports", "report.json", state, report_json)
#     report_md_path = _write_stage_text("reports", "report.md", state, "\n".join(md_lines))

#     state["report_path"] = report_md_path

#     return {
#         "report_json_path": report_json_path,
#         "report_md_path": report_md_path,
#     }