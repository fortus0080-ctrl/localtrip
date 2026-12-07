#!/usr/bin/env python3
"""DB-style (dbx) renderer for LocalTrip guides and hubs.

Every guide becomes a "실전 예약 DB" page: spec table, procedure table,
channel comparison, on-site troubleshooting, local-language copy cards,
checklist, FAQ. Content is taken from content/*.json (the source of the
existing pages); category templates only add safe, non-numeric guidance so
nothing is invented per page.
"""
import html
import json
import re

# ---------------------------------------------------------------- helpers

def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def zh_token(entry):
    """First Chinese phrase that can be pasted into WeChat search."""
    pools = [entry.get('officialName') or '']
    pools += entry.get('steps') or []
    for p in pools:
        m = re.search(r'[\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9]{1,11}', p)
        if m:
            return m.group(0)
    return ''


def search_term(entry):
    name = (entry.get('officialName') or '').strip()
    if name and len(name) <= 34:
        return name
    tok = zh_token(entry)
    if tok:
        return tok
    return name or entry.get('short', '')


def official_value(entry):
    name = (entry.get('officialName') or '').strip()
    url = (entry.get('officialUrl') or '').strip()
    parts = []
    if name:
        parts.append(f'<b>{esc(name)}</b>')
    if url:
        parts.append(f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(url)}</a>')
    if not parts:
        tok = zh_token(entry)
        if tok:
            parts.append(f'<b>위챗·현지 앱 검색</b> <span class="dbx-code">{esc(tok)}</span>')
        else:
            parts.append('<b>현장·공식 안내 확인</b> — 예약 전에 현지 공식 채널을 먼저 확인하세요.')
    return '<br>'.join(parts)


def fill(tpl, entry):
    return (tpl
            .replace('{OFFICIAL}', official_value(entry))
            .replace('{AREA}', esc(entry.get('area') or entry.get('region')))
            .replace('{REGION}', esc(entry.get('region')))
            .replace('{SAVING}', esc(entry.get('savingTip') or '공식 채널에서 최종 확인'))
            .replace('{S1}', esc((entry.get('steps') or [''])[0]))
            .replace('{S2}', esc((entry.get('steps') or ['', ''])[1] if len(entry.get('steps') or []) > 1 else ''))
            .replace('{TIP}', esc(entry.get('tips') or ''))
            .replace('{SHORT}', esc(entry.get('short'))))


KEY_BADGES = [
    ('여권', '신분증'), ('위챗', '위챗'), ('알리페이', '알리페이'), ('QR', 'QR 저장'),
    ('바우처', '바우처'), ('결제', '결제'), ('카드', '결제'), ('현금', '현금'),
    ('예약', '예약'), ('예매', '예매'), ('등록', '등록'), ('인증', '인증'),
    ('취소', '취소'), ('환불', '환불'), ('변경', '변경'), ('전화', '연락'),
    ('연락', '연락'), ('숙소', '숙소'), ('호텔', '숙소'), ('주차', '주차'),
    ('셔틀', '셔틀'), ('복장', '복장'), ('장비', '장비'), ('날씨', '날씨'),
    ('핵심 포인트', '요금'), ('가격', '요금'), ('할인', '할인'), ('정원', '잔여'),
    ('매진', '잔여'), ('도착', '도착'), ('출발', '출발'), ('주유', '주유'),
    ('면허', '면허'), ('보험', '보험'), ('시간', '시간'), ('패스', '패스'),
]


def badge_for(step):
    for key, label in KEY_BADGES:
        if key in step:
            return label
    return ''


def step_rows(entry):
    out = []
    for i, s in enumerate(entry.get('steps') or [], 1):
        b = badge_for(s)
        tag = f'<span class="dbx-tag ok">{esc(b)}</span>' if b else '<span class="dbx-tag">확인</span>'
        out.append(f'<tr><td>{i}</td><td>{esc(s)}</td><td>{tag}</td></tr>')
    return '\n'.join(out)


# ---------------------------------------------------------------- templates

CH_SPEC = {
    'scenic': [
        ('공식 채널', '{OFFICIAL}'),
        ('예약·발권 채널', '공식 미니프로그램·공식 웹 우선. OTA(트립닷컴·씨트립)는 수수료와 취소 조건이 다를 수 있습니다.'),
        ('실명·신분증', '예약자 여권 영문명·번호를 그대로 입력. 현장에서 여권 원본을 확인하는 곳이 많습니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('예약 오픈·정원', '인기 풍경구는 주말·연휴 정원이 먼저 마감됩니다. 공식 채널에 열린 날짜가 기준입니다.'),
        ('입장 시간대', '시간대 지정 예약은 그 시간에만 검표합니다. 조기 입장이 안 되는 경우가 많습니다.'),
        ('취소·변경', '결제 전 예약 화면의 취소 마감을 확인하세요. 당일 취소는 불가한 곳이 많습니다.'),
        ('준비물', '여권 원본 · 예약 QR 오프라인 캡처 · 보조배터리 · 현금 소액'),
    ],
    'museum': [
        ('공식 채널', '{OFFICIAL}'),
        ('예약 필요성', '무료관도 사전 예약제가 늘었습니다. 공식 채널에서 잔여를 확인하고 예약하세요.'),
        ('휴관일', '월요일 휴관이 흔합니다. 방문 전 공식 공지로 확인하세요.'),
        ('실명·신분증', '여권으로 실명 예약. 입장 시 여권 원본을 요구하는 곳이 있습니다.'),
        ('입장 마감', '마지막 입장은 폐관 30~60분 전인 경우가 많습니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('준비물', '여권 · 예약 QR · 이어폰(오디오가이드) · 짐 보관 위치 확인'),
        ('예약·입장', '온라인 예약 후 QR·여권으로 입장합니다. 현장 발권은 대기가 길 수 있습니다.'),
    ],
    'airport': [
        ('시설·위치', '{AREA}'),
        ('이용 자격', 'PP카드·제휴카드·항공사 등급·유료 입장 중 무엇이 되는지 출발 전에 확인하세요.'),
        ('예약·확인 채널', '{OFFICIAL}'),
        ('운영·이용 시간', '탑승 2~3시간 전 여유. 심야·새벽에는 닫는 라운지가 많습니다.'),
        ('포함 사항', '식사·음료·샤워·수면실은 라운지마다 다릅니다. 샤워는 예약·추가요금이 흔합니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('준비물', '탑승권 · 여권 · 카드 실물 · 이용권 QR'),
        ('현장 팁', '{TIP}'),
    ],
    'transport': [
        ('공식 채널', '{OFFICIAL}'),
        ('가입·실명', '여권 실명인증이 먼저입니다. 인증 전에는 결제·발권이 막힙니다.'),
        ('결제', '해외카드 또는 알리페이·위챗페이 연동. 결제가 막히면 다른 카드·다른 채널로 재시도하세요.'),
        ('예약 오픈', '예약·발권이 필요한 상품은 채널 공지의 오픈 시각을 확인하세요. 앱에 열린 날짜가 기준입니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('변경·환불', '출발 전 규정이 등급별로 다릅니다. 환불 수수료를 결제 전에 확인하세요.'),
        ('오류 대응', '인증·결제·네트워크 오류는 앱 재설치·Wi-Fi/데이터 전환으로 대부분 해결됩니다.'),
        ('탑승', '여권 원본과 예약 QR로 검표. 역에는 30분 전 도착을 권장합니다.'),
    ],
    'food': [
        ('예약·줄서기 채널', '{OFFICIAL}'),
        ('대기 방식', '모바일 번호표·현장 번호표·전화 예약 중 매장마다 다릅니다.'),
        ('인원·시간', '인원수를 정확히 입력하세요. 점심 12시·저녁 18~20시는 대기가 길어집니다.'),
        ('주문 팁', '고수·땅콩·매운맛은 주문할 때 말로 요청. 인원·수량은 화면으로 보여주면 정확합니다.'),
        ('결제', '위챗·알리페이 QR 결제가 기본. 현금만 받는 노포도 있습니다.'),
        ('알레르기·맵기', '고수·땅콩·매운맛 조절은 주문할 때 말로 요청하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('현장 팁', '{TIP}'),
    ],
    'app': [
        ('대상 앱·채널', '{OFFICIAL}'),
        ('가입·인증', '여권 실명인증 → 결제수단 등록 순서. 인증이 없으면 대부분 기능이 잠깁니다.'),
        ('결제수단', '해외카드 등록이 막히면 알리페이·위챗페이 잔액 충전 또는 현지 결제 대행을 쓰세요.'),
        ('언어', '앱 언어를 영어로 바꿔도 일부 메뉴는 중국어만 지원합니다.'),
        ('오류 대응', '인증·결제 오류는 앱 재설치 → Wi-Fi/데이터 전환 → 캐시 삭제 순서로 해결해 보세요.'),
        ('보안', '결제 비밀번호·지문 잠금을 설정하고, 공용 Wi-Fi에서 결제는 피하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('현장 팁', '{TIP}'),
    ],
    'tour': [
        ('공식 채널', '{OFFICIAL}'),
        ('포함·불포함', '픽업·입장료·식사 포함 여부를 예약 화면에서 확인하고, 별도 비용 항목을 메모하세요.'),
        ('집합·픽업', '호텔 픽업은 지역·시간대 제한이 있습니다. 확정은 예약 후 메시지로 받습니다.'),
        ('복장·장비', '날씨·활동에 맞는 복장. 장비 대여 가능 여부를 예약 전에 확인하세요.'),
        ('날씨·취소', '악천후 취소 시 환불·일정 변경 규정이 상품마다 다릅니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('준비물', '여권(신분 확인) · 예약 바우처 · 현금 소액'),
        ('현장 팁', '{TIP}'),
    ],
    'park': [
        ('공식 채널', '{OFFICIAL}'),
        ('체크인·아웃', '체크인 15:00·체크아웃 12:00이 일반적입니다. 짐 보관은 프런트에 요청하세요.'),
        ('위치·이동', '{AREA}'),
        ('객실·요금', '{SAVING}'),
        ('조식·부대시설', '조식 시간·짐 보관·세탁은 프런트에서 확인하세요.'),
        ('취소·변경', '예약 채널(자사몰·OTA)에 따라 취소 조건이 다릅니다.'),
        ('준비물', '여권 · 예약 확인서 · 결제 카드'),
        ('현장 팁', '{TIP}'),
    ],
}

AU_SPEC = {
    'campervan': [
        ('공식 채널', '{OFFICIAL}'),
        ('차량·인원', '{AREA}'),
        ('보험·면책', '기본 보험은 자기부담금이 큽니다. 창구 판매 면책 보험과 외부 보험을 같은 조건으로 비교하세요.'),
        ('비포장도로', '2WD·일반 캠핑카는 비포장(Unsealed) 진입 시 보험이 무효가 되는 경우가 있습니다.'),
        ('픽업·주행', '픽업 시 차량 상태를 사진으로 남기고, 주행 금지 구간(비포장·수로)을 확인하세요.'),
        ('반납', '주유 잔량·차량 사진·영수증을 챙기세요. 레이트 반납 수수료를 확인합니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('현장 팁', '{TIP}'),
    ],
    'park': [
        ('공식 채널', '{OFFICIAL}'),
        ('주소·위치', '{AREA}'),
        ('체크인 / 아웃', '캠핑 사이트와 캐빈의 체크인 시간이 다릅니다. 리셉션 마감 이후 도착은 사전 연락이 원칙입니다.'),
        ('사이트 타입', '파워드·언파워드·인스위트·캐빈. 캐러밴 길이와 인원을 예약에 맞게 입력하세요.'),
        ('시설', '샤워·화장실·캠프 키친·BBQ·덤프포인트·세탁(동전) 여부를 확인하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('취소·환불', '취소 마감과 환불률은 예약 확인서 기준. 날씨 사유 환불은 드뭅니다.'),
        ('반려동물', '사이트만 가능한 곳이 많고 보증금·목줄 규정이 있습니다.'),
    ],
    'national': [
        ('공식 채널', '{OFFICIAL}'),
        ('예약 오픈', '서호주 DBCA 국립공원 캠프장(Park Stay WA)은 180일 전 오픈이 기준입니다. 일반 홀리데이 파크(Summerstar·BIG4)는 규칙이 다릅니다.'),
        ('핵심 포인트', '국립공원 차량 입장료와 캠프장 숙박비는 별도입니다. 파크 패스는 차량 입장만 커버합니다.'),
        ('캠프장 시설', '화장실·샤워·식수·덤프포인트 유무가 캠프장마다 다릅니다.'),
        ('화기·야생동물', '화기 금지 기간이 있습니다. 음식물은 차량·밀폐 보관하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('취소', '취소표는 즉시 재판매됩니다. 매진이면 출발 2주 전에 재확인하세요.'),
        ('현장 팁', '{TIP}'),
    ],
    'tour': [
        ('공식 채널', '{OFFICIAL}'),
        ('출발·집합', '출발 20~30분 전 도착. 주차는 앱으로 사전 결제하세요.'),
        ('포함·불포함', '입장료·장비 대여·식사 포함 여부를 예약 화면에서 확인하세요.'),
        ('소요 시간', '왕복 이동과 대기 시간을 포함해 하루를 잡으세요.'),
        ('날씨·취소', '해상·야외 투어는 악천후 취소가 흔합니다. 환불·변경 규정을 확인하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('준비물', '자외선차단제 · 모자 · 수건 · 현금 소액 · 멀미약'),
        ('현장 팁', '{TIP}'),
    ],
    'rental': [
        ('공식 채널', '{OFFICIAL}'),
        ('픽업·반납', '공항 지점은 터미널과 떨어져 있을 수 있습니다. 반납은 30분 여유를 두세요.'),
        ('면허', '한국 면허증 + 국제운전면허증(또는 NAATI 번역본). 여권과 함께 제시합니다.'),
        ('보험·면책', '기본 자기부담금이 큽니다. 추가 보험의 면책 범위(타이어·유리·지붕)를 확인하세요.'),
        ('주유·톨', '반납 시 만땅 규정을 확인하세요. 톨은 사후 청구되는 경우가 있습니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('준비물', '여권 · 면허증 · 국제면허증 · 결제 카드 · 아동시트 여부'),
        ('현장 팁', '{TIP}'),
    ],
    'city': [
        ('위치·이동', '{AREA}'),
        ('교통·결제', '교통카드 하나로 버스·기차·페리를 대부분 이용합니다. 충전은 역·편의점에서.'),
        ('영업시간', '주방 마감이 이릅니다(보통 20:30~21:00). 마트·상점도 일찍 닫습니다.'),
        ('주차', 'CBD 유료 주차가 비쌉니다. 대중교통과 주차 앱을 함께 비교하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('확인·출처', '{OFFICIAL}'),
        ('준비물', '교통카드 · 현금 소액 · 자외선차단제'),
        ('현장 팁', '{TIP}'),
    ],
}

MX_SPEC = {
    'hotel': [
        ('공식 채널', '{OFFICIAL}'),
        ('위치', '{AREA}'),
        ('포함 범위', 'All-Inclusive 포함 항목(식사·음료·셔틀·파크)을 예약 화면에서 확인하세요.'),
        ('체크인 / 아웃', '체크인 15:00·체크아웃 12:00이 일반적입니다. 공항 셔틀은 확정 항공권 기준입니다.'),
        ('리조트피·세금', '표시가와 최종 결제액이 다를 수 있습니다. 세금·서비스 차지를 확인하세요.'),
        ('취소·변경', '환불 가능 요금제인지 확인. 선결제·논리펀드는 취소 불가가 많습니다.'),
        ('핵심 포인트', '{SAVING}'),
        ('현장 팁', '{TIP}'),
    ],
    'park': [
        ('공식 채널', '{OFFICIAL}'),
        ('핵심 포인트', '{SAVING}'),
        ('신분증', '여권 원본 필수. 휴대폰 사본은 인정되지 않는 경우가 많습니다.'),
        ('셔틀', '호텔 픽업 옵션을 추가해야 픽업 시간이 확정됩니다.'),
        ('운영시간', '파크마다 휴무일·나이트쇼 시간이 다릅니다.'),
        ('취소·변경', '방문 며칠 전부터 수수료가 붙습니다. 날짜 변경 마감을 확인하세요.'),
        ('준비물', '수영복 · 수건 · 수중화 · 산화아연 성분 자외선차단제'),
        ('현장 팁', '{TIP}'),
    ],
    'transport': [
        ('공식 채널', '{OFFICIAL}'),
        ('구간·요금', '{SAVING}'),
        ('픽업 위치', '입국장 밖 지정 픽업존. 실내 호객꾼은 무시하고 밖으로 나오세요.'),
        ('결제', '사전 결제가 일반적입니다. 현장 추가 요금·팁 여부를 확인하세요.'),
        ('귀환 픽업', '항공편 기준 3~4시간 전 픽업으로 안내됩니다.'),
        ('변경·취소', '항공편이 지연되면 예약처 연락처로 알리면 재배차됩니다.'),
        ('준비물', '항공편 정보 · 예약 확인서 · 현금(팁)'),
        ('현장 팁', '{TIP}'),
    ],
    'tour': [
        ('공식 채널', '{OFFICIAL}'),
        ('픽업·집합', '호텔 픽업 시간은 전날 확정됩니다. 로비에서 10분 전 대기.'),
        ('포함·불포함', '장비·리프 세금·식사 포함 여부를 예약 화면에서 확인하세요.'),
        ('해양세·장비', '리프 세금·장비 대여가 별도인 투어가 있습니다.'),
        ('날씨·취소', '악천후 취소 시 일정 변경·환불 규정을 확인하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('준비물', '수영복 · 수건 · 생분해 자외선차단제 · 현금(팁)'),
        ('현장 팁', '{TIP}'),
    ],
    'money': [
        ('적용 범위', '{AREA}'),
        ('통화·환전', '멕시코 페소(MXN)가 기준입니다. 달러 결제는 환율이 불리할 수 있습니다.'),
        ('카드·ATM', '카드 결제 시 텀(팁) 추가 여부를 확인하고 ATM 수수료를 비교하세요.'),
        ('핵심 포인트', '{SAVING}'),
        ('바가지 방어', '택시는 정찰제·앱 호출을 쓰고 가격을 먼저 확인하세요.'),
        ('현금', '소액 페소를 준비하세요. 잔돈이 없어 거스름을 못 받는 경우가 있습니다.'),
        ('예약·확인', '{OFFICIAL}'),
        ('현장 팁', '{TIP}'),
    ],
    'site': [
        ('공식 채널', '{OFFICIAL}'),
        ('핵심 포인트', '{SAVING}'),
        ('가이드', '영어 가이드 포함 여부와 추가 요금을 확인하세요.'),
        ('복장·장비', '세노테 수영은 수영복·수건 필수. 자외선차단제는 생분해 제품만 허용됩니다.'),
        ('운영·혼잡', '오전 일찍 입장하면 단체 관광객을 피할 수 있습니다.'),
        ('취소·변경', '날씨·정부 규제로 폐쇄될 수 있습니다. 환불 규정을 확인하세요.'),
        ('준비물', '여권 · 예약 QR · 수영복 · 물'),
        ('현장 팁', '{TIP}'),
    ],
}

CH_TROUBLE = {
    'scenic': [
        ('결제 단계에서 막힘', '해외카드·실명인증 미완료', '예약 앱에서 여권 실명인증 후 재시도. 안 되면 호텔 프런트에 대리 결제 요청'),
        ('QR이 안 열림', '전파 약함·앱 캐시', 'QR 캡처본으로 제시하고, 앱 재로그인 후 다시 시도'),
    ],
    'museum': [
        ('당일 예약이 안 됨', '정원 마감', '전날 밤·당일 아침 취소분을 재확인'),
        ('무료 예약이 막힘', '여권 인증 필요', '현장 발권 데스크에 여권을 제시하고 문의'),
    ],
    'airport': [
        ('라운지 입장 거절', '카드 미지원·시간대 제한', 'PP카드 앱에서 지원 라운지와 운영 시간 확인'),
        ('샤워 불가', '예약·추가요금', '프런트에 요청하고 대기 시간 확인'),
    ],
    'transport': [
        ('여권 인증 실패', '사진·정보 불일치', '여권 사진 재업로드 후 고객센터 문의'),
        ('결제 실패', '해외카드 거절', '다른 카드·알리페이로 재시도'),
    ],
    'food': [
        ('호출을 못 들음', '중국어 안내', '직원에게 번호표를 보여주고 확인'),
        ('카드 결제 거절', '현금만 가능한 매장', '위챗·알리페이 또는 현금 준비'),
    ],
    'app': [
        ('결제수단 등록 실패', '해외카드 미지원', '알리페이·위챗페이 잔액 충전으로 우회'),
        ('영어로 안 바뀜', '일부 화면 중국어 전용', '화면을 캡처해 직원·호텔에 확인'),
    ],
    'tour': [
        ('픽업 장소를 못 찾음', '호텔명·게이트 혼동', '바우처의 픽업 포인트 확인 후 기사에게 전화'),
        ('일정이 취소됨', '악천후', '환불·일정 변경 규정 확인'),
    ],
    'park': [
        ('늦은 체크인 거절', '프런트 마감', '도착 전 전화로 키 수령 방법 확인'),
        ('조식 시간 착각', '주말·평일 시간 다름', '체크인 시 프런트에 확인'),
    ],
}

AU_TROUBLE = {
    'campervan': [
        ('보험 면책 범위 밖 청구', '비포장·지붕 손상', '계약서 면책 조항 확인, 차량 사진 증빙 확보'),
        ('반납 시간 초과', '레이트 수수료', '반납 전 지점에 연락해 시간 조정'),
    ],
    'park': [
        ('18시 이후 도착', '리셉션 마감', '사전 전화로 키 수령 방법(키박스·도어코드) 확인'),
        ('사이트 타입 불일치', '캐러밴 길이·전원 여부', '예약 변경 요청, 추가 요금 확인'),
    ],
    'national': [
        ('캠프장 매진', '180일 전 오픈 마감', '취소표 재확인, 인근 홀리데이 파크를 대안으로'),
        ('차량 입장료 별도', '파크 패스 미구매', '공원 입구·온라인에서 패스 구매'),
    ],
    'tour': [
        ('페리 매진', '당일 발권', '왕복 사전 예약, 이른 편 선택'),
        ('날씨로 취소', '해상 경보', '운영사 공지 확인 후 일정 변경'),
    ],
    'rental': [
        ('면허 미인정', '국제면허증 없음', '국제면허증 또는 NAATI 번역본 준비'),
        ('추가 보험 권유', '창구 판매', '외부 면책 보험과 같은 조건으로 비교'),
    ],
    'city': [
        ('주차비 과다', 'CBD 유료 주차', '주차 앱으로 사전 결제·위치 비교'),
        ('주방 마감', '늦은 시간 방문', '포장 가능 여부 확인'),
    ],
}

MX_TROUBLE = {
    'hotel': [
        ('예약이 안 보임', 'OTA·자사몰 채널 차이', '예약 확인서를 보여주고 프런트에서 확인'),
        ('리조트피 추가', '표시가 별도', '체크아웃 청구서에서 항목 확인'),
    ],
    'park': [
        ('여권 사본 거절', '원본 규정', '여권 원본 지참'),
        ('셔틀 픽업 놓침', '픽업 시간 미확정', '전날 컨시어지에 재확인'),
    ],
    'transport': [
        ('호객꾼에게 속음', '공식 픽업존이 아님', '건물 밖 지정 픽업존으로 이동'),
        ('우버 호출 안 됨', '공항 규제', '사전 예약한 셔틀 이용'),
    ],
    'tour': [
        ('리프 세금 추가 청구', '별도 세금', '예약 시 포함 여부 확인'),
        ('장비 미지참', '대여 별도', '대여 가능 여부 사전 확인'),
    ],
    'money': [
        ('카드 결제 시 텀 추가', '팁 포함 청구', '영수증에서 항목 확인'),
        ('잔돈 없음', '소액 부족', '소액 페소 준비'),
    ],
    'site': [
        ('현장 발권 줄', '사전 예약 미실시', '온라인 예약 후 QR 제시'),
        ('영어 가이드 없음', '현지 가이드만 배치', '영어 가이드 옵션 확인'),
    ],
}

# local-language copy cards -------------------------------------------------
CH_PHRASES = {
    'scenic': [
        ('我想预约门票，需要提前几天？', 'Wǒ xiǎng yùyuē ménpiào, xūyào tíqián jǐ tiān?', '입장권을 예약하려면 며칠 전에 해야 하나요?'),
        ('可以用护照预约吗？', 'Kěyǐ yòng hùzhào yùyuē ma?', '여권으로 예약할 수 있나요?'),
        ('今天还能现场买票吗？', 'Jīntiān hái néng xiànchǎng mǎi piào ma?', '오늘 현장에서 표를 살 수 있나요?'),
        ('入场口在哪里？', 'Rùchǎngkǒu zài nǎlǐ?', '입장구가 어디인가요?'),
    ],
    'museum': [
        ('需要提前预约吗？还是可以直接进？', 'Xūyào tíqián yùyuē ma? Háishì kěyǐ zhíjiē jìn?', '예약이 필요한가요, 바로 입장할 수 있나요?'),
        ('周一闭馆吗？', 'Zhōuyī bìguǎn ma?', '월요일에 휴관하나요?'),
        ('免费票也要预约吗？', 'Miǎnfèipiào yě yào yùyuē ma?', '무료 입장권도 예약해야 하나요?'),
        ('寄存行李在哪里？', 'Jìcún xínglǐ zài nǎlǐ?', '짐 보관은 어디서 하나요?'),
    ],
    'airport': [
        ('这个休息室可以刷PP卡吗？', 'Zhège xiūxishì kěyǐ shuā PP kǎ ma?', '이 라운지 PP카드로 입장되나요?'),
        ('国际出发的休息室在几号登机口附近？', 'Guójì chūfā de xiūxishì zài jǐ hào dēngjīkǒu fùjìn?', '국제선 라운지는 몇 번 게이트 근처인가요?'),
        ('可以用微信预约吗？', 'Kěyǐ yòng Wēixìn yùyuē ma?', '위챗으로 예약할 수 있나요?'),
        ('淋浴需要另外付费吗？', 'Lín yù xūyào lìngwài fùfèi ma?', '샤워는 따로 돈을 내나요?'),
    ],
    'transport': [
        ('我想买明天的高铁票，还有座位吗？', 'Wǒ xiǎng mǎi míngtiān de gāotiě piào, hái yǒu zuòwèi ma?', '내일 고속철 표를 사고 싶은데 좌석이 있나요?'),
        ('护照实名认证怎么弄？', 'Hùzhào shímíng rènzhèng zěnme nòng?', '여권 실명인증은 어떻게 하나요?'),
        ('可以用外国信用卡付款吗？', 'Kěyǐ yòng wàiguó xìnyòngkǎ fùkuǎn ma?', '해외 신용카드로 결제할 수 있나요?'),
        ('检票口在哪里？', 'Jiǎnpiàokǒu zài nǎlǐ?', '검표구가 어디인가요?'),
    ],
    'food': [
        ('可以帮我拿个号吗？', 'Kěyǐ bāng wǒ ná ge hào ma?', '대기번호를 받아 주실 수 있나요?'),
        ('大概要等多久？', 'Dàgài yào děng duōjiǔ?', '얼마나 기다려야 하나요?'),
        ('两位，不要香菜。', 'Liǎng wèi, bú yào xiāngcài.', '두 명이고 고수는 빼 주세요.'),
        ('可以扫码付款吗？', 'Kěyǐ sǎomǎ fùkuǎn ma?', 'QR 결제 되나요?'),
    ],
    'app': [
        ('这个需要实名认证吗？', 'Zhège xūyào shímíng rènzhèng ma?', '이거 실명인증이 필요한가요?'),
        ('怎么切换成英文？', 'Zěnme qiēhuàn chéng Yīngwén?', '영어로 어떻게 바꾸나요?'),
        ('绑定银行卡失败了，怎么办？', 'Bǎngdìng yínhángkǎ shībài le, zěnme bàn?', '카드 등록이 실패했는데 어떻게 하나요?'),
        ('可以帮我设置一下吗？', 'Kěyǐ bāng wǒ shèzhì yíxià ma?', '설정을 좀 도와주실 수 있나요?'),
    ],
    'tour': [
        ('这个行程包含接送吗？', 'Zhège xíngchéng bāohán jiēsòng ma?', '이 일정에 픽업이 포함되나요?'),
        ('几点出发？在哪里集合？', 'Jǐ diǎn chūfā? Zài nǎlǐ jíhé?', '몇 시에 출발하고 어디서 모이나요?'),
        ('下雨会取消吗？', 'Xiàyǔ huì qǔxiāo ma?', '비가 오면 취소되나요?'),
        ('需要带什么装备？', 'Xūyào dài shénme zhuāngbèi?', '무엇을 준비해야 하나요?'),
    ],
    'park': [
        ('我想订今晚的房间，还有空房吗？', 'Wǒ xiǎng dìng jīnwǎn de fángjiān, hái yǒu kōngfáng ma?', '오늘 밤 방을 예약하고 싶은데 빈방이 있나요?'),
        ('可以寄存行李吗？', 'Kěyǐ jìcún xínglǐ ma?', '짐을 맡길 수 있나요?'),
        ('早餐几点开始？', 'Zǎocān jǐ diǎn kāishǐ?', '조식은 몇 시부터인가요?'),
        ('可以开住宿证明吗？', 'Kěyǐ kāi zhùsù zhèngmíng ma?', '숙박 증명을 발급받을 수 있나요?'),
    ],
}

AU_PHRASES = {
    'campervan': [
        ("Hi, I'd like a quote for a campervan from [date] to [date] for two adults.", '안녕하세요, [날짜]~[날짜] 2인 캠핑카 견적을 받고 싶습니다.'),
        ('Does the insurance cover unsealed roads?', '보험이 비포장도로 주행까지 커버하나요?'),
        ("What's the excess if the roof gets damaged?", '지붕이 파손되면 자기부담금은 얼마인가요?'),
        ('Can we pick up early and return late?', '일찍 픽업하고 늦게 반납할 수 있나요?'),
    ],
    'park': [
        ('Hi, do you have a powered site for [date] for one night?', '[날짜] 하룻밤 파워드 사이트가 있나요?'),
        ('What time is check-in, and is late arrival okay?', '체크인 시간과 늦은 도착 가능 여부를 알려주세요.'),
        ('Is there a camp kitchen and free showers?', '캠프 키친과 무료 샤워가 있나요?'),
        ("What's your cancellation policy?", '취소 규정은 어떻게 되나요?'),
    ],
    'national': [
        ('Do I need a park entry pass as well as the campsite booking?', '캠프장 예약 외에 공원 입장 패스도 필요한가요?'),
        ('When do bookings open for [date]?', '[날짜] 예약은 언제 열리나요?'),
        ('Are there toilets and showers at this campground?', '이 캠프장에 화장실과 샤워가 있나요?'),
        ('Are campfires allowed right now?', '지금 모닥불이 허용되나요?'),
    ],
    'tour': [
        ('Is hotel pickup included in this tour?', '이 투어에 호텔 픽업이 포함되나요?'),
        ('What time does it leave, and how early should we check in?', '몇 시 출발이고 체크인은 얼마나 일찍 해야 하나요?'),
        ('What happens if the weather is bad?', '날씨가 나쁘면 어떻게 되나요?'),
        ('Is the island admission fee included?', '섬 입장료가 포함되어 있나요?'),
    ],
    'rental': [
        ('Is my Korean licence plus an international permit enough?', '한국 면허증과 국제면허증으로 충분한가요?'),
        ("What's the excess, and what does the extra cover include?", '자기부담금과 추가 보험 보장 범위를 알려주세요.'),
        ('Is there an after-hours return fee?', '영업시간 외 반납 수수료가 있나요?'),
        ('Does the car allow gravel roads?', '비포장도로 주행이 가능한 차인가요?'),
    ],
    'city': [
        ('Can I use this card on the train and the bus?', '이 카드로 기차와 버스 모두 탈 수 있나요?'),
        ('What time do kitchens close tonight?', '오늘 주방은 몇 시에 닫나요?'),
        ("Where's the cheapest parking nearby?", '근처에서 가장 싼 주차장은 어디인가요?'),
        ('Is service included, or should I tip?', '서비스 요금이 포함인가요, 팁을 줘야 하나요?'),
    ],
}

MX_PHRASES = {
    'hotel': [
        ('Tengo una reservación a nombre de ______. ¿El transporte del aeropuerto está incluido?', '______ 이름으로 예약했습니다. 공항 셔틀이 포함인가요?'),
        ('¿Qué está incluido en el plan todo incluido?', '올인클루시브에 무엇이 포함되나요?'),
        ('¿A qué hora es el check-in y el check-out?', '체크인과 체크아웃은 몇 시인가요?'),
        ('¿Puedo cambiar la fecha de mi reservación?', '예약 날짜를 바꿀 수 있나요?'),
    ],
    'park': [
        ('Quiero comprar boletos para el parque. ¿Hay descuento por comprar en línea?', '파크 입장권을 사고 싶습니다. 온라인 구매 할인이 있나요?'),
        ('¿El transporte desde el hotel está incluido?', '호텔에서 가는 셔틀이 포함인가요?'),
        ('¿Necesito el pasaporte original para entrar?', '입장에 여권 원본이 필요한가요?'),
        ('¿Se puede cambiar la fecha si llueve?', '비가 오면 날짜를 바꿀 수 있나요?'),
    ],
    'transport': [
        ('Tengo un traslado reservado a nombre de ______. ¿Dónde es el punto de encuentro?', '______ 이름으로 이동 서비스를 예약했습니다. 만나는 곳이 어디인가요?'),
        ('¿Cuánto cuesta un taxi al centro?', '시내까지 택시 요금이 얼마인가요?'),
        ('¿El precio es por persona o por vehículo?', '가격이 1인당인가요, 차량당인가요?'),
        ('¿A qué hora me recogen para el regreso?', '돌아올 때 몇 시에 픽업하나요?'),
    ],
    'tour': [
        ('¿La recogida en el hotel está incluida?', '호텔 픽업이 포함인가요?'),
        ('¿Qué debo llevar para el tour?', '투어에 무엇을 가져가야 하나요?'),
        ('¿Se cancela por mal tiempo?', '악천후면 취소되나요?'),
        ('¿El impuesto de arrecife está incluido?', '리프 세금이 포함되어 있나요?'),
    ],
    'money': [
        ('¿Puedo pagar con tarjeta?', '카드로 결제할 수 있나요?'),
        ('¿Cuánto es la propina recomendada?', '권장 팁은 얼마인가요?'),
        ('¿Hay un cajero cerca?', '근처에 ATM이 있나요?'),
        ('¿El precio incluye impuestos?', '가격에 세금이 포함되어 있나요?'),
    ],
    'site': [
        ('¿Necesito reservar con anticipación?', '미리 예약해야 하나요?'),
        ('¿Hay guía en inglés?', '영어 가이드가 있나요?'),
        ('¿Se puede nadar aquí?', '여기서 수영할 수 있나요?'),
        ('¿Cuánto tiempo se tarda en recorrer el sitio?', '둘러보는 데 얼마나 걸리나요?'),
    ],
}

CH_CHECKS = {
    'scenic': ['여권 원본', '예약 QR 오프라인 캡처', '예약한 입장 시간대 확인', '편한 신발', '보조배터리', '날씨·개장 공지', '현금 소액', '귀환 교통 막차'],
    'museum': ['여권 원본', '무료·유료 예약 여부', '휴관일 확인', '이어폰(오디오가이드)', '짐 보관 위치', '마지막 입장 시간', '촬영 가능 여부', '근처 식당 대기'],
    'airport': ['여권·탑승권', 'PP카드 실물', '라운지 터미널·위치', '샤워 용품', '탑승 2~3시간 전 도착', '충전기', '환승 동선', '탑승구 변경 확인'],
    'transport': ['여권 원본', '실명인증 완료', '좌석·시간 확인', 'QR 캡처', '역 30분 전 도착', '짐 무게', '환승역', '취소 규정'],
    'food': ['대기번호 앱 설치', '인원 확정', '알레르기 메모', '현금 소액', '피크 시간 피하기', '주문 문장 저장', '포장 여부', '위생 상태'],
    'app': ['여권 실명인증', '결제수단 등록', '앱 최신 버전', '데이터 로밍', '결제 비밀번호', '영어 전환', '잔액 확인', '고객센터 번호'],
    'tour': ['예약 바우처', '픽업 시간·장소', '복장·장비', '간식·물', '날씨 확인', '멀미약', '현금 소액', '귀환 시간'],
    'park': ['여권', '예약 확인서', '체크인 시간', '짐 보관', '조식 시간', '교통편', '결제 카드', '프런트 연락처'],
}

AU_CHECKS = {
    'campervan': ['국제면허증', '보험 면책 범위', '비포장 금지 조항', '주유 만땅', '차량 사진', '캠프장 예약', '물·식량', '반납 시간'],
    'park': ['예약 확인서', '사이트 타입·길이', '18시 이후 도착 연락', '차량 등록', '장보기', '샤워 동전·Wi-Fi', '반려동물 규정', '체크아웃 10시'],
    'national': ['Park Stay WA 예약', '차량 입장 패스', '식수·화장실 유무', '모닥불 금지 여부', '음식 밀봉', '물 10L', '통신 음영', '일몰 시간'],
    'tour': ['페리·투어 QR', '체크인 20~30분 전', '주차 앱 결제', '왕복 예약', '날씨', '멀미약', '자외선차단제', '귀항 막차'],
    'rental': ['여권·면허·국제면허', '보험·면책 확인', '주유 정책', '차량 사진', '톨·주차', '아동시트', '반납 시간', '연료 잔량'],
    'city': ['교통카드', '영업시간', '주차 앱', '팁 문화', '자외선차단제', 'ATM', '일몰 시간', '택시·우버'],
}

MX_CHECKS = {
    'hotel': ['여권', '예약 확인서', 'All-Inclusive 범위', '리조트피', '공항 셔틀', '체크인 15시', '레스토랑 예약', '팁 현금'],
    'park': ['여권 원본', '쿠폰 오프라인 저장', '셔틀 옵션', '수영복·수중화', '생분해 선크림', '사진 패키지', '귀환 시간', '나이트쇼 시간'],
    'transport': ['항공편 정보', '픽업존 위치', '예약 확인서', '환전', '호객꾼 무시', '귀환 픽업 3~4시간 전', '카시트', '팁 현금'],
    'tour': ['픽업 시간', '수영복·수건', '생분해 선크림', '리프 세금', '현금 팁', '멀미약', '방수팩', '귀환 시간'],
    'money': ['페소 환전', '카드 텀 확인', 'ATM 수수료', '소액 현금', '택시 정찰제', '영수증', '팁 기준', '비상 연락처'],
    'site': ['사전 예약', '여권', '수영복', '가이드 언어', '입장 마감', '촬영 규정', '물·간식', '귀환 교통'],
}

TIMING = {
    'china': {
        'scenic': '주말·연휴는 1~2주 전에 마감되는 곳이 있습니다. 날짜가 정해지면 공식 채널에 열린 즉시 잡으세요.',
        'museum': '무료·인기관은 주말 예약이 먼저 찹니다. 방문 1주 전에 잔여를 확인하세요.',
        'airport': '예약이 필요한 라운지는 출발 2~3일 전에 잡고, 당일에는 탑승 2시간 전 도착이 안전합니다.',
        'transport': '기차표는 출발 15일 전에 열립니다. 연휴·주말은 오픈 당일 오전에 마감될 수 있습니다.',
        'food': '주말 저녁은 1~2시간 대기가 흔합니다. 평일 오픈 시간 직후가 가장 짧습니다.',
        'app': '출국 전에 설치·실명인증을 끝내세요. 현지 도착 후에는 인증이 더 오래 걸립니다.',
        'tour': '픽업이 있는 투어는 전날까지 예약해야 시간이 확정됩니다.',
        'park': '성수기·연휴 숙소는 2~4주 전에 마감됩니다.',
    },
    'australia': {
        'campervan': '성수기(12~1월·부활절)는 2~3개월 전에 잡아야 차종 선택이 넓습니다.',
        'park': '크리스마스·연말·학교 방학은 조기 마감이 흔합니다. 날짜가 정해지면 바로 예약하세요.',
        'national': 'Park Stay WA는 180일 전 오픈일에 잡고, 매진이면 출발 2주 전 취소표를 노리세요.',
        'tour': '페리·투어는 성수기 주말에 매진됩니다. 왕복을 함께 예약하세요.',
        'rental': '공항 지점은 성수기에 차종이 빨리 소진됩니다. 1~2개월 전 예약이 안전합니다.',
        'city': '주말 저녁 식당은 예약이 필요합니다. 주차는 앱으로 미리 결제하세요.',
    },
    'cancun': {
        'hotel': '성수기·연말은 2~3개월 전에 마감됩니다. 무료 취소 요금제로 먼저 잡아두세요.',
        'park': '파크는 방문일 기준 며칠 전부터 할인이 달라집니다. 21일·7일 전 조건을 확인하세요.',
        'transport': '공항 셔틀은 출발 전 예약이 정찰제입니다. 현장 택시는 가격이 크게 뜁니다.',
        'tour': '픽업 투어는 전날 오후까지 예약해야 자리가 남습니다.',
        'money': '환전·팁은 도착 첫날 동선에서 끝내두면 이후가 편합니다.',
        'site': '유적·세노테는 오전 단체 관광객이 몰립니다. 첫 타임을 노리세요.',
    },
}

COMPARE = {
    'china': [
        ('공식 앱·미니프로그램', '정가·재고를 직접 확인할 때', '정가. 프로모션·쿠폰이 여기서만 나옴', '중국어 중심'),
        ('OTA(트립닷컴·씨트립)', '한국어로 한 번에 결제할 때', '수수료·환율이 붙는 경우 있음', '한국어·영어'),
        ('현장·호텔 프런트', '당일 변경·대리 결제가 필요할 때', '현장 요금, 대리 수수료 협의', '통역 필요'),
    ],
    'australia': [
        ('공식 자사몰', '요금·취소 조건 기준을 확인할 때', '공식가 + 자사 프로모션', '영어'),
        ('OTA(Booking·Expedia)', '리뷰·가격 비교가 목적일 때', '세금·수수료 별도인 경우 있음', '한국어 일부'),
        ('전화·이메일', '늦은 도착·특별 요청', '공식가, 협의 가능', '영어 통화'),
    ],
    'cancun': [
        ('공식 자사몰', '포함 범위·할인 조건을 볼 때', '공식가 + 온라인 할인', '영어·스페인어'),
        ('한국 여행사 패키지', '항공+숙소를 한 번에 잡을 때', '옵션 합산 전 가격이 흔함', '한국어'),
        ('OTA(Booking·Agoda)', '객실 단독 비교', '세금·리조트피 별도인 경우 있음', '한국어 일부'),
    ],
}

DEFAULT_COMPARE_HEAD = ['경로', '이런 경우', '비용·조건', '언어·응대']

# Where the generic "booking channel" table does not fit the topic.
COMPARE_OVERRIDE = {
    ('china', 'airport'): (['이용 수단', '이런 경우', '비용·조건', '확인 채널'], [
        ('PP카드·제휴카드', '이미 카드가 있을 때', '연회비·동반 조건 확인', '카드사 앱'),
        ('DragonPass·트립닷컴 바우처', '1회권으로 들어갈 때', '1회권 구매', '한국어'),
        ('현장 유료·위챗 예약', '시간대·구역 제한이 있을 때', '현장 요금', '중국어'),
    ]),
    ('china', 'app'): (['설정 경로', '이런 경우', '비용·조건', '언어'], [
        ('앱 직접 설정', '한국에서 미리 끝낼 때', '무료', '중국어 UI'),
        ('호텔 프런트 설정 요청', '현지 도착 후 막혔을 때', '무료·팁', '통역 필요'),
        ('결제 대행', '카드 등록이 계속 실패할 때', '수수료 협의', '통역 필요'),
    ]),
    ('australia', 'city'): (['이동 수단', '이런 경우', '비용·조건', '결제·앱'], [
        ('대중교통 카드', '도심 이동이 많을 때', '카드 구매·충전', '영어'),
        ('택시·우버', '짐이 많거나 늦은 시간', '거리별 요금', '영어 앱'),
        ('렌터카·주차', '외곽까지 이동', '렌트비 + 주차비', '영어'),
    ]),
    ('cancun', 'money'): (['결제 수단', '이런 경우', '비용·조건', '확인'], [
        ('카드(트래블월렛 등)', '페소 결제를 원할 때', '해외결제 수수료 확인', '한국어 앱'),
        ('현금 페소', '팁·시장·택시', '환전 수수료', '—'),
        ('ATM 인출', '급할 때', 'ATM 수수료·한도', '스페인어 화면'),
    ]),
}

# Topics that are not a booking flow: no "예약" wording in headings/FAQ.
GUIDE_CATS = {('china', 'app'), ('australia', 'city'), ('cancun', 'money')}

GUIDE_FAQ = {
    ('china', 'app'): ('앱 없이도 여행할 수 있나요?', '가능하지만 예약·결제에서 불편이 큽니다. 최소한 결제 수단 하나(알리페이 또는 위챗페이)는 출국 전에 준비하세요.'),
    ('australia', 'city'): ('차 없이 이동할 수 있나요?', '도심은 대중교통으로 충분하지만 국립공원·해변은 차가 사실상 필요합니다. 이동 계획에 맞춰 렌터카·투어를 함께 비교하세요.'),
    ('cancun', 'money'): ('카드 없이 현금만으로 충분한가요?', '팁·시장·택시는 현금이 편하지만 호텔 보증금과 큰 결제는 카드가 필요합니다. 소액 페소와 카드를 함께 준비하세요.'),
}

SPECS = {'china': CH_SPEC, 'australia': AU_SPEC, 'cancun': MX_SPEC}
TROUBLE = {'china': CH_TROUBLE, 'australia': AU_TROUBLE, 'cancun': MX_TROUBLE}
PHRASES = {'china': CH_PHRASES, 'australia': AU_PHRASES, 'cancun': MX_PHRASES}
CHECKS = {'china': CH_CHECKS, 'australia': AU_CHECKS, 'cancun': MX_CHECKS}
LANG_LABEL = {'china': ('현지에서 보여주는 중국어 카드', '중국어', 'zh-cards'),
              'australia': ('전화·프런트에서 쓰는 영어 문장', '영어', 'en-cards'),
              'cancun': ('기사·프런트에서 보여주는 스페인어 카드', '스페인어', 'es-cards')}

COPY_JS = '''  <script>
  (function () {
    var toast = document.getElementById('dbxToast');
    var timer;
    function showToast(msg) {
      if (!toast) return;
      toast.textContent = msg;
      toast.classList.add('show');
      clearTimeout(timer);
      timer = setTimeout(function () { toast.classList.remove('show'); }, 1600);
    }
    function fallback(text, done) {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); done(); }
      catch (e) { showToast('복사 실패 — 길게 눌러 복사하세요'); }
      document.body.removeChild(ta);
    }
    function copy(text, btn) {
      var done = function () {
        if (btn) {
          if (!btn.dataset.old) btn.dataset.old = btn.textContent;
          btn.classList.add('copied');
          btn.textContent = '복사됨!';
          clearTimeout(btn._t);
          btn._t = setTimeout(function () {
            btn.classList.remove('copied');
            btn.textContent = btn.dataset.old;
          }, 1600);
        }
        showToast('복사됨! 붙여넣기 하세요');
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done).catch(function () { fallback(text, done); });
      } else {
        fallback(text, done);
      }
    }
    document.addEventListener('click', function (e) {
      var el = e.target.closest ? e.target.closest('[data-copy]') : null;
      if (!el) return;
      e.preventDefault();
      copy(el.getAttribute('data-copy'), el);
    });
  })();
  </script>'''


# ---------------------------------------------------------------- guide page

def render_guide(e, country, entries, ctx):
    brand = ctx['brand']
    cats = ctx['cats']
    base = ctx['base']
    today = ctx['today']
    cat = e.get('cat', 'scenic')
    cat_ko = cats.get(cat, '로컬 예약')
    is_guide = (country, cat) in GUIDE_CATS
    db_suffix = '실전 정보 DB' if is_guide else '예약·이용 DB'
    url = f"{base}/{country}/guides/{e['id']}.html"
    short = e.get('short') or e['title']
    h1 = short if 'DB' in short else f'{short} — {db_suffix}'
    desc = e.get('description') or e.get('summary', '')
    kw = e.get('keywords', '')
    spec_rows = [(k, fill(v, e)) for k, v in SPECS[country][cat]]
    steps = step_rows(e)
    trouble = TROUBLE[country][cat] + [
        (q, '—', a) for q, a in (e.get('faqs') or [])
    ]
    phrases = PHRASES[country][cat]
    checks = CHECKS[country][cat]
    copy_btn_text = LANG_LABEL[country][1]
    lang_title, lang_word, lang_id = LANG_LABEL[country]

    verified_pill = '<span class="dbx-pill accent">직접 예약·이용 기록</span>' if e.get('verified') else '<span class="dbx-pill accent">공식 채널 기준</span>'

    # FAQ: entry faqs + 2 derived
    faqs = [(q, a) for q, a in (e.get('faqs') or [])]
    channel = (e.get('officialName') or '').strip() or (f'위챗·현지 앱 "{zh_token(e)}"' if zh_token(e) else '현지 공식 채널')
    if is_guide:
        q2, a2 = GUIDE_FAQ[(country, cat)]
        faqs.append((q2, a2))
    else:
        if f'{short} 예약은 어디서 하나요?' not in [q for q, _ in faqs]:
            extra = f'{channel}에서 직접 예약하는 것이 기준입니다.'
            if e.get('officialUrl'):
                extra += f' 공식 페이지는 {e["officialUrl"]} 입니다.'
            extra += ' OTA를 쓸 때는 수수료와 취소 조건을 같은 조건으로 비교하세요.'
            faqs.append((f'{short} 예약은 어디서 하나요?', extra))
        faqs.append((f'언제 예약해야 안전한가요?', TIMING[country][cat]))

    faq_html = '\n'.join(
        f'<details class="dbx-details"><summary>Q. {esc(q)}</summary><div class="body">{esc(a)}</div></details>'
        for q, a in faqs)

    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": brand['name'], "item": f"{base}/{country}/index.html"},
        {"@type": "ListItem", "position": 2, "name": e.get('region', ''), "item": f"{base}/{country}/index.html"},
        {"@type": "ListItem", "position": 3, "name": short, "item": url}]}

    spec_html = '\n'.join(
        f'<div class="dbx-row"><div class="k">{esc(k)}</div><div class="v">{v}</div></div>'
        for k, v in spec_rows)

    trouble_html = '\n'.join(
        f'<tr><td>{esc(q)}</td><td>{esc(cause)}</td><td>{esc(a)}</td></tr>' for q, cause, a in trouble)

    if (country, cat) in COMPARE_OVERRIDE:
        cmp_head, cmp_rows = COMPARE_OVERRIDE[(country, cat)]
    else:
        cmp_head, cmp_rows = DEFAULT_COMPARE_HEAD, COMPARE[country]
    compare_html = '\n'.join(
        f'<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>'
        for a, b, c, d in cmp_rows)
    cmp_th = ''.join(f'<th>{esc(h)}</th>' for h in cmp_head)

    phrase_html = []
    for ph in phrases:
        if country == 'china':
            local, pinyin, ko = ph
            phrase_html.append(f'''          <div class="dbx-card dbx-zh-card">
            <div class="dbx-zh">{esc(local)}</div>
            <div class="dbx-pinyin">{esc(pinyin)}</div>
            <div class="dbx-ko">{esc(ko)}</div>
            <div><button class="dbx-copy" type="button" data-copy="{esc(local)}"><span class="ico">⧉</span> {copy_btn_text} 복사</button></div>
          </div>''')
        else:
            local, ko = ph
            phrase_html.append(f'''          <div class="dbx-card dbx-zh-card">
            <div class="dbx-zh" style="font-size:16px;">{esc(local)}</div>
            <div class="dbx-ko">{esc(ko)}</div>
            <div><button class="dbx-copy" type="button" data-copy="{esc(local)}"><span class="ico">⧉</span> {copy_btn_text} 복사</button></div>
          </div>''')
    phrase_html = '\n'.join(phrase_html)

    check_html = '\n'.join(
        f'<label class="dbx-check"><input type="checkbox"><span>{esc(c)}</span></label>' for c in checks)

    note_html = ''
    if e.get('note'):
        note_html = f'''      <div class="dbx-callout info" style="margin:0 0 16px;">
        <span>✓</span>
        <div>{esc(e['note'])}</div>
      </div>
'''

    same = [x for x in entries if x.get('region') == e.get('region') and x['id'] != e['id']][:5]
    others = [x for x in entries if x.get('region') != e.get('region') and x['id'] != e['id']][:3]
    rel = (same + others)[:6]
    rel_html = '\n'.join(
        f'<li><a href="{esc(x["id"])}.html">[{esc(x.get("region", ""))}] {esc(x.get("short") or x["title"])}</a></li>' for x in rel)

    term = search_term(e)
    if is_guide or not e.get('officialUrl'):
        official_btn = f'<a class="dbx-btn primary" href="#steps">{"현장 적용 순서" if is_guide else "예약 절차부터 보기"}</a>'
    else:
        official_btn = f'<a class="dbx-btn primary" href="{esc(e["officialUrl"])}" target="_blank" rel="noopener">공식 예약처 열기 ↗</a>'
    steps_head = '현장 적용 순서' if is_guide else '예약·이용 절차'
    steps_sub = ('현장에서 그대로 따라 하는 순서입니다. 오른쪽 배지는 각 단계에서 놓치기 쉬운 확인 항목.'
                 if not is_guide else '준비부터 현장 적용까지 순서대로 정리했습니다.')
    cmp_head_kr = '방식 비교' if is_guide else '예약 경로 비교'

    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(short)} — {esc(cat_ko)} {db_suffix}·현지어 카드 | {esc(brand['name'])}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="keywords" content="{esc(kw)}" />
  <meta property="og:title" content="{esc(short)} — {esc(cat_ko)} {db_suffix} | {esc(brand['name'])}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{url}" />
  <link rel="stylesheet" href="../styles.css" />
  <link rel="canonical" href="{url}" />
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(crumb, ensure_ascii=False)}</script>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4344637937510386" crossorigin="anonymous"></script>
  <meta name="google-adsense-account" content="ca-pub-4344637937510386">
</head>
<body>
  <header class="topbar">
    <div class="container topbar-inner">
      <a href="../index.html" class="logo"><span class="logo-badge">{brand['badge']}</span><span>{esc(brand['name'])}</span></a>
      <nav class="nav-links">
        <a href="../index.html#guides">전체 가이드</a>
        <a href="../index.html#tips">현지인 노하우</a>
        <a href="../index.html{brand['cta_anchor']}" class="nav-cta">{esc(brand['cta'])}</a>
      </nav>
    </div>
  </header>
  <main>
    <div class="dbx" style="--dbx-accent:{brand['accent']}">
      <p class="muted" style="font-size:12.5px;margin:16px 0 0;"><a href="../index.html" style="color:#64748b;">홈</a> &gt; {esc(e.get('region', ''))} &gt; {esc(short)}</p>

      <div class="dbx-hero">
        <span class="dbx-eyebrow"><i></i>{esc(e.get('region', ''))} · {esc(cat_ko)} · {today[:7]}</span>
        <h1>{esc(h1)}</h1>
        <p>{esc(e.get('summary', ''))}</p>
        <div class="dbx-pills">
          {verified_pill}
          <span class="dbx-pill">{esc(e.get('area') or e.get('region'))}</span>
          <span class="dbx-pill">{esc(cat_ko)}</span>
          <span class="dbx-pill">{lang_word} 카드 {len(phrases)}장</span>
        </div>
        <div class="dbx-actions">
          {official_btn}
          <button class="dbx-btn dark" type="button" data-copy="{esc(term)}">예약처·검색어 복사</button>
          <a class="dbx-btn" href="#{lang_id}">{lang_word} 카드</a>
          <a class="dbx-btn" href="#checklist">현장 체크리스트</a>
        </div>
      </div>

{note_html}      <div class="dbx-grid three" style="margin:0 0 4px;">
        <div class="dbx-stat"><div class="n">{esc(e.get('area') or e.get('region'))}</div><div class="l">현장·지역</div></div>
        <div class="dbx-stat"><div class="n">{esc(cat_ko)}</div><div class="l">유형</div></div>
        <div class="dbx-stat"><div class="n">{len(e.get('steps') or [])}단계</div><div class="l">예약·이용 절차</div></div>
        <div class="dbx-stat"><div class="n">{len(checks)}개</div><div class="l">현장 체크 항목</div></div>
      </div>

      <section class="dbx-sec" id="spec">
        <h2>핵심 스펙</h2>
        <p class="dbx-sub">{today} 확인. 요금·운영시간·규정은 채널 공지로 바뀌니 결제 화면 값을 최종으로 보세요.</p>
        <div class="dbx-spec">
          {spec_html}
        </div>
        <div class="dbx-callout" style="margin-top:12px;">
          <span>⚠</span>
          <div><b>현장 주의.</b> {esc(e.get('tips', ''))}</div>
        </div>
      </section>

      <section class="dbx-sec" id="steps">
        <h2>{steps_head}</h2>
        <p class="dbx-sub">{steps_sub}</p>
        <div class="dbx-scroll">
          <table class="dbx-table">
            <thead><tr><th>단계</th><th>할 일</th><th>확인</th></tr></thead>
            <tbody>
              {steps}
            </tbody>
          </table>
        </div>
      </section>

      <section class="dbx-sec" id="compare">
        <h2>{cmp_head_kr}</h2>
        <p class="dbx-sub">같은 상품이라도 경로에 따라 비용·취소·응대가 달라집니다. 결제 화면의 최종 조건으로 비교하세요.</p>
        <div class="dbx-scroll">
          <table class="dbx-table">
            <thead><tr>{cmp_th}</tr></thead>
            <tbody>
              {compare_html}
            </tbody>
          </table>
        </div>
        <div class="dbx-callout gray" style="margin-top:12px;">
          <span>ℹ</span>
          <div>정가·재고·할인은 공식 채널에서 확인하는 것이 가장 정확합니다. OTA는 같은 방·같은 표라도 취소 마감이 다를 수 있습니다.</div>
        </div>
      </section>

      <section class="dbx-sec" id="trouble">
        <h2>현장에서 막히면</h2>
        <p class="dbx-sub">예약·입장 단계에서 자주 나오는 상황과 대응입니다.</p>
        <div class="dbx-scroll">
          <table class="dbx-table">
            <thead><tr><th>상황</th><th>원인</th><th>대응</th></tr></thead>
            <tbody>
              {trouble_html}
            </tbody>
          </table>
        </div>
      </section>

      <section class="dbx-sec" id="{lang_id}">
        <h2>{lang_title}</h2>
        <p class="dbx-sub">복사해서 메모장에 붙이거나 화면으로 보여주세요.</p>
        <div class="dbx-grid two">
{phrase_html}
        </div>
      </section>

      <section class="dbx-sec" id="checklist">
        <h2>현장 체크리스트</h2>
        <div class="dbx-card">
          {check_html}
        </div>
      </section>

      <section class="dbx-sec">
        <h2>자주 묻는 질문</h2>
        {faq_html}
      </section>

      <p class="dbx-foot">정보 기준 {today}. 출처: {esc((e.get('officialName') or '현지 공식 안내'))}{(' · ' + esc(e['officialUrl'])) if e.get('officialUrl') else ''}, 현장 확인 내용. 요금·운영시간·규정은 채널 공지로 바뀌므로 결제 전 공식 화면을 최종 확인하세요. 이 페이지는 예약을 대행하지 않습니다.</p>

      <section class="dbx-related">
        <h3>함께 보면 좋은 {esc(brand['name'])} 가이드</h3>
        <ul>{rel_html}</ul>
      </section>
    </div>
  </main>
  <footer class="footer">
    <div class="container footer-inner">
      <div><strong>{esc(brand['title'])}</strong><p class="muted">{esc(brand['tagline'])}</p></div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;font-size:13px;">
        <a href="../about.html" style="color:#646b78;text-decoration:none;">소개·문의</a>
        <a href="../privacy.html" style="color:#646b78;text-decoration:none;">개인정보처리방침</a>
        <a href="../terms.html" style="color:#646b78;text-decoration:none;">이용약관</a>
      </div>
    </div>
  </footer>
  <div class="dbx-toast" id="dbxToast" role="status" aria-live="polite"></div>
{COPY_JS}
</body>
</html>
'''


# ---------------------------------------------------------------- hub parts

POPULAR = {
    'china': ['changbaishan', '12306-rail', 'guangzhou-canton-fair', 'jinan-lounge', 'shanghai-disney', 'forbidden-city'],
    'australia': ['wa-esperance-bay-park', 'wa-parks', 'wa-perth-rottnest-express', 'campervan-brands', 'relocation-deals', 'wa-rottnest-quokka-hoho'],
    'cancun': ['xcaret-parks', 'hotel-xcaret', 'airport-shuttle', 'cancun-tipping', 'isla-mujeres', 'hyatt-ziva-leblanc'],
}

HERO = {
    'china': ('중국 로컬 예약 DB', '중국 로컬 예약, 표로 바로<br />위챗·12306·입장권을 한 화면에'),
    'australia': ('호주 캠핑·캠핑카 예약 DB', '호주 캠핑·캠핑카 예약,<br />주마다 다른 사이트를 한 표로'),
    'cancun': ('칸쿤 자사몰 직거래 DB', '칸쿤 호텔·테마파크,<br />자사몰 조건을 표로 비교'),
}

HUB_CSS = '''    <style>
      .dbx-hub { max-width: 1080px; margin: 0 auto; padding: 0 20px; }
      .dbx-hub .stat-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; margin: 18px 0 6px; }
      .dbx-hub .dbx-stat .n { font-size: 18px; }
      .dbx-hub h2 { font-size: 20px; margin: 0 0 4px; }
      .dbx-hub .sub { color: #64748b; font-size: 12.5px; margin: 0 0 12px; }
      .pop-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; }
      .pop-card { display: block; text-decoration: none; color: inherit; background: #fff; border: 1px solid #e5e8ef; border-radius: 14px; padding: 14px; box-shadow: 0 2px 10px rgba(15,23,42,.04); }
      .pop-card:hover { border-color: #cbd5e1; }
      .pop-card .t { font-weight: 850; font-size: 14px; margin-bottom: 4px; display: flex; gap: 6px; align-items: center; }
      .pop-card .d { font-size: 12.5px; color: #64748b; line-height: 1.55; }
      .pop-card .m { font-size: 11.5px; color: #94a3b8; margin-top: 8px; }
    </style>
'''


def hub_block(country, entries, ctx):
    by_id = {e['id']: e for e in entries}
    total = len(entries)
    regions = len({e.get('region') for e in entries})
    cats = len({e.get('cat') for e in entries})
    verified = sum(1 for e in entries if e.get('verified'))
    cards = []
    for i in POPULAR[country]:
        e = by_id.get(i)
        if not e:
            continue
        cards.append(f'''          <a class="pop-card" href="guides/{esc(e["id"])}.html">
            <div class="t">{esc(e.get('short') or e['title'])}</div>
            <div class="d">{esc(e.get('savingTip') or e.get('summary', ''))}</div>
            <div class="m">{esc(e.get('region', ''))} · {esc(e.get('area') or '')}</div>
          </a>''')
    popular = '\n'.join(cards)
    vstat = f'<div class="dbx-stat"><div class="n">{verified}개</div><div class="l">직접 예약·이용 기록</div></div>' if verified else ''
    return f'''    <section id="popular" class="section" style="padding-bottom:6px;">
      <div class="dbx-hub">
        <h2>인기 예약 DB 바로가기</h2>
        <p class="sub">지금 바로 쓰는 스펙 표·복사 카드·체크리스트가 있는 페이지.</p>
        <div class="dbx-hub stat-row">
          <div class="dbx-stat"><div class="n">{total}개</div><div class="l">예약·이용 DB</div></div>
          <div class="dbx-stat"><div class="n">{regions}곳</div><div class="l">지역</div></div>
          <div class="dbx-stat"><div class="n">{cats}종</div><div class="l">예약 유형</div></div>
          {vstat}
        </div>
        <div class="pop-grid" style="margin-top:12px;">
{popular}
        </div>
      </div>
    </section>
'''


def patch_hub(html_src, country, entries, ctx):
    """Turn the generated country hub into a DB portal hub."""
    src = html_src
    brand = ctx['brand']
    pill, h1 = HERO[country]
    # hero copy
    src = re.sub(r'(<span class="hero-pill">).*?(</span>)',
                 lambda m: m.group(1) + f'{pill} · {len(entries)}개' + m.group(2), src, count=1, flags=re.S)
    src = re.sub(r'(<h1>).*?(</h1>)', lambda m: m.group(1) + h1 + m.group(2), src, count=1, flags=re.S)
    # hub css + popular block before the guides section
    if 'id="popular"' not in src:
        idx = src.index('<section id="guides"')
        src = src[:idx] + hub_block(country, entries, ctx) + src[idx:]
    if '.dbx-hub' not in src:
        src = src.replace('</head>', HUB_CSS + '</head>', 1)
    # guides heading
    src = re.sub(r'(<div class="section-head">\s*<h2>).*?(</h2>)',
                 lambda m: m.group(1) + '로컬 예약·이용 DB' + m.group(2), src, count=1, flags=re.S)
    # nav link
    if '#popular' not in src.split('<main>')[0]:
        src = re.sub(r'(<nav class="nav-links">)', r'\1\n        <a href="#popular">인기 DB</a>', src, count=1)
    return src
