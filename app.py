
import os, secrets, json, time, socket
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def normalize_db_url(url):
    if not url:
        return "sqlite:///" + os.path.join(BASE_DIR, "taekwondo_care.db")
    # Older providers may return postgres://; SQLAlchemy expects postgresql://
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url

DATABASE_URL = normalize_db_url(os.environ.get("DATABASE_URL") or os.environ.get("TKD_DATABASE_URL"))
SECRET_KEY = os.environ.get("TKD_SECRET_KEY") or secrets.token_hex(32)
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL","").rstrip("/")

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.secret_key = SECRET_KEY
app.config.update(
    SQLALCHEMY_DATABASE_URI=DATABASE_URL,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(
        os.environ.get("TKD_COOKIE_SECURE") == "1"
        if os.environ.get("TKD_COOKIE_SECURE") is not None
        else PUBLIC_BASE_URL.startswith("https://")
    ),
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)
db = SQLAlchemy(app)

ASSESSMENTS = [{"area": "발·발목", "item": "발 아치 기능", "point": "서기/움직임 시 아치와 발목 정렬", "criteria": ["통증 또는 수행 곤란", "아치·발목 정렬이 크게 무너짐", "아치 저하 있으나 기능 수행 가능", "아치·발목 정렬을 안정적으로 유지"], "recs": ["숏풋(Short Foot)", "발가락 벌리기", "한발 균형"]}, {"area": "발·발목", "item": "발목 배굴", "point": "Knee-to-Wall, 뒤꿈치 유지", "criteria": ["통증으로 검사 불가", "배굴 제한 또는 큰 좌우차", "약한 제한/보상동작", "좌우 안정적으로 수행"], "recs": ["Knee-to-Wall 모빌리티", "종아리 스트레칭", "발목 모빌리티 + 스쿼트"]}, {"area": "발·발목", "item": "한발 카프레이즈", "point": "높이·정렬 유지", "criteria": ["수행 불가/통증", "5회 미만", "5~10회", "10회 이상 안정 수행"], "recs": ["양발 카프레이즈", "보조 한발 카프레이즈", "한발 카프레이즈 2~3세트"]}, {"area": "발·발목", "item": "발목 한발 안정성", "point": "한발서기 시 발목 흔들림", "criteria": ["수행 불가/통증", "5초 미만 또는 큰 흔들림", "5~15초, 약간 흔들림", "15초 이상 안정"], "recs": ["벽 지지 한발서기", "밸런스 훈련", "한발서기 + 공 주고받기"]}, {"area": "무릎·하지정렬", "item": "딥 스쿼트", "point": "발-무릎-골반-몸통 정렬", "criteria": ["수행 불가/통증", "깊이 부족 또는 심한 정렬 붕괴", "깊이 확보, 반복 시 일부 무너짐", "5회 이상 올바른 정렬"], "recs": ["박스 스쿼트", "보조 스쿼트", "발목/고관절 가동성"]}, {"area": "무릎·하지정렬", "item": "한발 스쿼트", "point": "무릎 valgus·골반 드롭 관찰", "criteria": ["수행 불가/통증", "무릎/골반 크게 무너짐", "수행 가능하나 약간 흔들림", "정렬 유지하며 반복 수행"], "recs": ["스텝다운 보조", "중둔근 활성", "밴드 워크"]}, {"area": "무릎·하지정렬", "item": "포워드 런지", "point": "전후 안정성과 무릎 정렬", "criteria": ["수행 불가/통증", "균형 또는 정렬 유지 실패", "수행 가능, 약간 흔들림", "좌우 안정적 반복"], "recs": ["스플릿 스쿼트", "보조 런지", "리버스 런지"]}, {"area": "무릎·하지정렬", "item": "스텝다운", "point": "계단 하강 시 무릎·골반 제어", "criteria": ["수행 불가/통증", "무릎 안쪽 붕괴/골반 드롭 큼", "약간의 보상", "안정적 제어"], "recs": ["낮은 박스 스텝다운", "중둔근 강화", "느린 스텝다운"]}, {"area": "고관절·골반", "item": "고관절 굴곡 가동성", "point": "무릎을 가슴 쪽으로 당길 때 골반 제어", "criteria": ["통증/검사 불가", "가동범위 제한 큼", "경미한 제한", "좌우 충분하고 대칭"], "recs": ["힙 플렉션 모빌리티", "90/90", "스쿼트 연계"]}, {"area": "고관절·골반", "item": "고관절 회전", "point": "내·외회전 좌우차", "criteria": ["통증/검사 불가", "큰 제한/좌우차", "경미한 차이", "좌우 균형 좋음"], "recs": ["90/90 힙 스위치", "회전 모빌리티", "발차기 준비동작"]}, {"area": "고관절·골반", "item": "싱글레그 브리지", "point": "골반 수평·둔근 사용", "criteria": ["수행 불가/통증", "골반 회전/햄스트링 보상 큼", "수행 가능, 약간 흔들림", "안정적으로 반복"], "recs": ["양발 브리지", "둔근 활성", "싱글레그 브리지"]}, {"area": "고관절·골반", "item": "골반 안정성", "point": "한발서기/보행 시 골반 드롭", "criteria": ["통증/수행 불가", "골반 드롭 큼", "가벼운 흔들림", "골반 수평 유지"], "recs": ["중둔근 활성", "사이드스텝", "밴드 워크"]}, {"area": "코어·몸통", "item": "프론트 플랭크", "point": "척추 중립·골반 유지", "criteria": ["자세 만들기 불가", "10초 미만/큰 무너짐", "10~30초 안정", "30초 이상 안정"], "recs": ["데드버그", "무릎 플랭크", "플랭크 + 숄더탭"]}, {"area": "코어·몸통", "item": "사이드 플랭크", "point": "측면 코어·골반 유지", "criteria": ["수행 불가/통증", "10초 미만", "10~20초", "20초 이상 안정"], "recs": ["무릎 사이드플랭크", "사이드플랭크", "힙 리프트"]}, {"area": "코어·몸통", "item": "데드버그", "point": "사지 움직임 중 허리·골반 제어", "criteria": ["패턴 수행 불가", "허리가 크게 뜨거나 협응 실패", "일부 보상", "좌우 안정적으로 수행"], "recs": ["기본 데드버그", "호흡 연습", "교차 데드버그"]}, {"area": "코어·몸통", "item": "몸통 회전 제어", "point": "회전 시 골반·흉곽 분리", "criteria": ["통증/수행 불가", "분리 어려움/균형 상실", "부분 수행", "좌우 부드럽고 안정"], "recs": ["하프니링 회전", "오픈북", "밴드 로테이션"]}, {"area": "상체·어깨", "item": "푸시업", "point": "머리-몸통-골반 정렬", "criteria": ["수행 불가/통증", "1~4회 또는 정렬 무너짐", "5~9회 안정", "10회 이상 안정"], "recs": ["벽 푸시업", "인클라인 푸시업", "푸시업 2~3세트"]}, {"area": "상체·어깨", "item": "견갑 안정성", "point": "푸시업/팔들기 시 날개뼈 제어", "criteria": ["통증/수행 불가", "winging/보상 큼", "경미한 보상", "안정적 움직임"], "recs": ["월슬라이드", "스캐풀라 푸시업", "Y-T 패턴"]}, {"area": "상체·어깨", "item": "어깨 굴곡 가동성", "point": "팔을 위로 들 때 허리 보상", "criteria": ["통증/검사 불가", "큰 제한/허리 과신전", "경미한 제한", "귀 옆까지 안정적"], "recs": ["월슬라이드", "광배 스트레칭", "오버헤드 리치"]}, {"area": "상체·어깨", "item": "상체 자세 제어", "point": "서기 시 머리·흉곽·골반 정렬", "criteria": ["통증/심한 불편", "전방머리/흉곽 보상 큼", "경미한 자세 편위", "자연스러운 중립 정렬"], "recs": ["턱 당기기", "흉추 신전", "벽 정렬 + 호흡"]}, {"area": "균형·협응", "item": "한발서기", "point": "시선 고정, 골반·발목 제어", "criteria": ["수행 불가", "5초 미만", "5~15초", "15초 이상 안정"], "recs": ["벽 지지 한발서기", "한발서기", "한발서기 + 공"]}, {"area": "균형·협응", "item": "크로스 패턴", "point": "반대 팔·다리 교차 협응", "criteria": ["패턴 수행 불가", "잦은 순서 오류", "느리지만 수행", "리듬 있게 정확 수행"], "recs": ["버드독 기초", "크로스 크롤", "리듬 크로스 크롤"]}, {"area": "균형·협응", "item": "라인 홉", "point": "좌우/전후 빠른 점프 협응", "criteria": ["수행 불가/통증", "리듬 지속 어려움", "기본 리듬 수행", "빠르고 안정적"], "recs": ["양발 작은 점프", "줄넘기 기초", "라인홉"]}, {"area": "균형·협응", "item": "반응 스텝", "point": "시각/청각 신호 반응", "criteria": ["수행 불가", "반응 느리고 방향 오류 많음", "기본 반응 가능", "빠르고 정확"], "recs": ["컬러콘 반응", "미러드릴 기초", "랜덤 콘 터치"]}, {"area": "파워·민첩성", "item": "제자리멀리뛰기", "point": "팔 스윙·고관절 폭발력·착지", "criteria": ["수행 불가/통증", "점프/착지 패턴 불안정", "기본 점프 가능", "강한 추진과 안정 착지"], "recs": ["점프 앤 스틱", "스쿼트 점프 기초", "브로드점프"]}, {"area": "파워·민첩성", "item": "수직 점프", "point": "삼중신전과 착지", "criteria": ["수행 불가/통증", "추진/착지 패턴 불안정", "기본 수행 가능", "폭발적이고 안정적"], "recs": ["포고점프", "스쿼트점프", "반복 점프"]}, {"area": "파워·민첩성", "item": "사이드 셔플", "point": "측면 이동·감속", "criteria": ["수행 불가/통증", "발 꼬임/상체 제어 어려움", "기본 수행", "빠르고 안정적"], "recs": ["사이드스텝", "낮은 자세 이동", "셔플 + 방향전환"]}, {"area": "파워·민첩성", "item": "방향전환", "point": "가속-감속-재가속", "criteria": ["수행 불가/통증", "감속 시 균형 상실", "기본 방향전환 가능", "낮은 중심으로 빠르게 수행"], "recs": ["감속 스텝", "콘 드릴 기초", "5-10-5 기초"]}, {"area": "착지·부상예방", "item": "양발 착지", "point": "무릎·발·골반 정렬, 소음", "criteria": ["통증/착지 불가", "무릎 붕괴/딱딱한 착지", "경미한 흔들림", "조용하고 안정적"], "recs": ["드롭 스쿼트", "점프 앤 스틱", "박스 드롭 착지"]}, {"area": "착지·부상예방", "item": "한발 착지", "point": "한발 안정성과 무릎 제어", "criteria": ["통증/착지 불가", "균형 상실/valgus 큼", "2~3초 유지 가능", "3초 이상 안정 유지"], "recs": ["낮은 높이 한발 착지", "홉 앤 스틱", "스케이터 착지"]}, {"area": "착지·부상예방", "item": "반복 점프 착지", "point": "피로 중 정렬 유지", "criteria": ["수행 불가/통증", "반복 시 자세 급격히 무너짐", "일부 보상", "반복 중 정렬 유지"], "recs": ["포고점프 기초", "점프 앤 스틱", "연속 포고"]}, {"area": "착지·부상예방", "item": "감속 능력", "point": "달리기 후 2~3스텝 내 제동", "criteria": ["수행 불가/통증", "상체 쏠림/무릎 붕괴", "감속 가능하나 흔들림", "안정적으로 제동"], "recs": ["감속 드릴", "스텝 앤 홀드", "런-스틱"]}, {"area": "태권도 특화", "item": "지지발 안정성", "point": "발차기 중 지지발·골반 제어", "criteria": ["통증/수행 불가", "지지발 흔들림/균형 상실", "기본 수행, 약간 흔들림", "안정적으로 유지"], "recs": ["한발 균형", "지지발 피벗 기초", "벽 지지 발차기"]}, {"area": "태권도 특화", "item": "발차기 재수축", "point": "차기 후 무릎 회수", "criteria": ["수행 불가", "회수 없이 발이 떨어짐", "느리지만 회수", "빠르고 정확하게 재수축"], "recs": ["챔버 홀드", "저속 발차기", "반복 챔버"]}, {"area": "태권도 특화", "item": "골반 회전", "point": "돌려차기 시 몸통·골반 타이밍", "criteria": ["통증/수행 불가", "회전 부족/상체만 회전", "기본 회전 가능", "연속적이고 효율적"], "recs": ["피벗 드릴", "힙 로테이션", "슬로우 돌려차기"]}, {"area": "태권도 특화", "item": "좌우 발차기 균형", "point": "양쪽 기술 안정성 비교", "criteria": ["한쪽 수행 불가/통증", "좌우 차이 매우 큼", "경미한 좌우 차이", "좌우 모두 안정적"], "recs": ["약측 챔버", "약측 균형 집중훈련", "약측 반복량 소폭 증가"]}]

class User(db.Model):
    __tablename__="users"
    id=db.Column(db.Integer, primary_key=True)
    username=db.Column(db.String(120), unique=True, nullable=False)
    password_hash=db.Column(db.String(255), nullable=False)
    display_name=db.Column(db.String(120), nullable=False)
    role=db.Column(db.String(30), nullable=False, default="coach")
    created_at=db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Student(db.Model):
    __tablename__="students"
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(120), nullable=False)
    birth=db.Column(db.String(20))
    grade=db.Column(db.String(40))
    start_date=db.Column(db.String(20))
    memo=db.Column(db.Text)
    active=db.Column(db.Boolean, nullable=False, default=True)
    created_at=db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Measurement(db.Model):
    __tablename__="measurements"
    id=db.Column(db.Integer, primary_key=True)
    student_id=db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    measured_at=db.Column(db.String(20), nullable=False, index=True)
    coach_name=db.Column(db.String(120))
    condition=db.Column(db.String(50))
    mode=db.Column(db.String(20), nullable=False, default="core")
    scores_json=db.Column(db.Text, nullable=False)
    metrics_json=db.Column(db.Text, nullable=False, default="{}")
    created_by=db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at=db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at=db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

class ParentLink(db.Model):
    __tablename__="parent_links"
    id=db.Column(db.Integer, primary_key=True)
    student_id=db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    token=db.Column(db.String(128), unique=True, nullable=False, index=True)
    enabled=db.Column(db.Boolean, nullable=False, default=True)
    created_at=db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class LoginAttempt(db.Model):
    __tablename__="login_attempts"
    id=db.Column(db.Integer, primary_key=True)
    key=db.Column(db.String(255), nullable=False, index=True)
    attempted_at=db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

def init_db():
    with app.app_context():
        db.create_all()
        if User.query.count() == 0:
            username=os.environ.get("TKD_ADMIN_USER","admin")
            password=os.environ.get("TKD_ADMIN_PASSWORD","change-me-1234")
            user=User(
                username=username,
                password_hash=generate_password_hash(password),
                display_name=os.environ.get("TKD_ADMIN_NAME","관리자"),
                role="admin"
            )
            try:
                db.session.add(user)
                db.session.commit()
                print(f"[FIRST LOGIN] username={username} password={password}")
            except IntegrityError:
                db.session.rollback()

def csrf_token():
    token=session.get("csrf_token")
    if not token:
        token=secrets.token_urlsafe(32)
        session["csrf_token"]=token
    return token

app.jinja_env.globals["csrf_token"]=csrf_token

@app.before_request
def csrf_and_session():
    if session.get("user_id"):
        session.permanent=True
    if request.method in ("POST","PUT","PATCH","DELETE"):
        # Login form has token in form. API uses header.
        expected=session.get("csrf_token")
        supplied=request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
        if request.endpoint not in ("parent_report",) and expected and supplied != expected:
            # First login submission may have token generated by template.
            return jsonify({"error":"보안 토큰이 만료되었습니다. 새로고침 후 다시 시도해 주세요."}), 403 if request.path.startswith("/api/") else 403


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options","nosniff")
    response.headers.setdefault("X-Frame-Options","SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy","strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy","camera=(), microphone=(), geolocation=()")
    if request.is_secure or request.headers.get("X-Forwarded-Proto")=="https":
        response.headers.setdefault("Strict-Transport-Security","max-age=31536000; includeSubDomains")
    return response

def login_required(fn):
    @wraps(fn)
    def inner(*a,**kw):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error":"login_required"}),401
            return redirect(url_for("login"))
        return fn(*a,**kw)
    return inner

def detect_lan_ip():
    """Best-effort LAN IPv4 used for same-WiFi parent sharing."""
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        s.connect(("8.8.8.8",80))
        ip=s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return None

def share_base_info():
    # Explicit production address always wins.
    if PUBLIC_BASE_URL:
        return PUBLIC_BASE_URL, "public"

    host=(request.host or "").split(":")[0].lower()
    scheme=request.headers.get("X-Forwarded-Proto", request.scheme or "http")
    port=request.host.split(":")[1] if ":" in request.host else None

    # If the user is already accessing through a real hostname/LAN IP,
    # preserve that exact origin.
    if host not in ("127.0.0.1","localhost","::1"):
        return request.host_url.rstrip("/"), "network"

    # localhost is useless on a parent's phone. For local Windows use,
    # generate a LAN address usable by devices on the same Wi-Fi.
    lan=detect_lan_ip()
    if lan and not lan.startswith("127."):
        suffix=f":{port}" if port else (":5000" if scheme=="http" else "")
        return f"{scheme}://{lan}{suffix}", "lan"

    return request.host_url.rstrip("/"), "local_only"

def public_base():
    return share_base_info()[0]

def client_key(username):
    ip=request.headers.get("X-Forwarded-For",request.remote_addr or "unknown").split(",")[0].strip()
    return f"{ip}:{username.lower()}"

def login_rate_limited(key):
    cutoff=datetime.utcnow()-timedelta(minutes=10)
    LoginAttempt.query.filter(LoginAttempt.attempted_at < cutoff).delete()
    db.session.commit()
    return LoginAttempt.query.filter(LoginAttempt.key==key,LoginAttempt.attempted_at>=cutoff).count() >= 8

def register_failed_login(key):
    db.session.add(LoginAttempt(key=key))
    db.session.commit()

@app.get("/login")
def login():
    if session.get("user_id"): return redirect("/")
    return render_template("login.html")

@app.post("/login")
def login_post():
    username=request.form.get("username","")
    key=client_key(username)
    if login_rate_limited(key):
        return render_template("login.html",error="로그인 시도가 너무 많습니다. 잠시 후 다시 시도해 주세요."),429
    user=User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash,request.form.get("password","")):
        register_failed_login(key)
        return render_template("login.html",error="아이디 또는 비밀번호를 확인해 주세요."),401
    session.clear()
    session["user_id"]=user.id
    session["display_name"]=user.display_name
    session["role"]=user.role
    session["csrf_token"]=secrets.token_urlsafe(32)
    session.permanent=True
    return redirect("/")

@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.get("/")
@login_required
def index():
    return render_template("app.html",user=session.get("display_name","지도자"))

@app.get("/api/bootstrap")
@login_required
def bootstrap():
    students=[{
        "id":s.id,"name":s.name,"birth":s.birth,"grade":s.grade,
        "start_date":s.start_date,"memo":s.memo,"active":s.active
    } for s in Student.query.filter_by(active=True).order_by(Student.name).all()]
    measurements=[]
    for m in Measurement.query.order_by(Measurement.measured_at,Measurement.id).all():
        measurements.append({
            "id":m.id,"student_id":m.student_id,"measured_at":m.measured_at,
            "coach_name":m.coach_name,"condition":m.condition,"mode":m.mode,
            "scores":json.loads(m.scores_json),"metrics":json.loads(m.metrics_json or "{}")
        })
    links={p.student_id:p.token for p in ParentLink.query.filter_by(enabled=True).all()}
    share_url,share_scope=share_base_info()
    return jsonify({
        "students":students,
        "measurements":measurements,
        "assessments":ASSESSMENTS,
        "parent_links":links,
        "csrf_token":csrf_token(),
        "share_base_url":share_url,
        "share_scope":share_scope
    })

@app.post("/api/students")
@login_required
def create_student():
    try:
        d=request.get_json(silent=True) or {}
        name=(d.get("name") or "").strip()
        if not name:
            return jsonify({"error":"수련생 이름을 입력해 주세요."}),400
        s=Student(
            name=name,
            birth=(d.get("birth") or "").strip() or None,
            grade=(d.get("grade") or "").strip() or None,
            start_date=(d.get("start_date") or "").strip() or None,
            memo=(d.get("memo") or "").strip() or None,
            active=True
        )
        db.session.add(s)
        db.session.commit()
        return jsonify({"ok":True,"id":s.id,"name":s.name})
    except Exception as e:
        db.session.rollback()
        app.logger.exception("student registration failed")
        return jsonify({"error":"수련생 저장에 실패했습니다. 서버 DB 상태를 확인해 주세요.","detail":str(e)}),500

@app.put("/api/students/<int:sid>")
@login_required
def update_student(sid):
    s=db.session.get(Student,sid)
    if not s:return jsonify({"error":"not_found"}),404
    d=request.get_json(force=True)
    s.name=d.get("name",s.name);s.birth=d.get("birth");s.grade=d.get("grade");s.start_date=d.get("start_date");s.memo=d.get("memo")
    db.session.commit();return jsonify({"ok":True})

@app.delete("/api/students/<int:sid>")
@login_required
def delete_student(sid):
    s=db.session.get(Student,sid)
    if not s:return jsonify({"error":"not_found"}),404
    Measurement.query.filter_by(student_id=sid).delete()
    ParentLink.query.filter_by(student_id=sid).delete()
    db.session.delete(s);db.session.commit()
    return jsonify({"ok":True})

@app.post("/api/measurements")
@login_required
def create_measurement():
    d=request.get_json(force=True)
    m=Measurement(
        student_id=d["student_id"],measured_at=d["measured_at"],coach_name=d.get("coach_name"),
        condition=d.get("condition"),mode=d.get("mode","core"),
        scores_json=json.dumps(d.get("scores",[]),ensure_ascii=False),
        metrics_json=json.dumps(d.get("metrics",{}),ensure_ascii=False),
        created_by=session["user_id"]
    )
    db.session.add(m);db.session.commit();return jsonify({"id":m.id})

@app.put("/api/measurements/<int:mid>")
@login_required
def update_measurement(mid):
    m=db.session.get(Measurement,mid)
    if not m:return jsonify({"error":"not_found"}),404
    d=request.get_json(force=True)
    m.measured_at=d["measured_at"];m.coach_name=d.get("coach_name");m.condition=d.get("condition");m.mode=d.get("mode","core")
    m.scores_json=json.dumps(d.get("scores",[]),ensure_ascii=False);m.metrics_json=json.dumps(d.get("metrics",{}),ensure_ascii=False);m.updated_at=datetime.utcnow()
    db.session.commit();return jsonify({"ok":True})

@app.delete("/api/measurements/<int:mid>")
@login_required
def delete_measurement(mid):
    m=db.session.get(Measurement,mid)
    if not m:return jsonify({"error":"not_found"}),404
    db.session.delete(m);db.session.commit();return jsonify({"ok":True})

@app.post("/api/students/<int:sid>/parent-link")
@login_required
def parent_link(sid):
    row=ParentLink.query.filter_by(student_id=sid,enabled=True).first()
    if not row:
        row=ParentLink(student_id=sid,token=secrets.token_urlsafe(32),enabled=True)
        db.session.add(row);db.session.commit()
    base_url,scope=share_base_info()
    warning=None
    if scope=="lan":
        warning="이 링크는 현재 같은 와이파이에 연결된 기기에서만 열립니다. 집 등 외부에서 보려면 온라인 서버 주소가 필요합니다."
    elif scope=="local_only":
        warning="현재 외부에서 열 수 있는 공유 주소를 만들 수 없습니다."
    return jsonify({"url":base_url+"/p/"+row.token,"token":row.token,"scope":scope,"warning":warning})

@app.post("/api/students/<int:sid>/parent-link/reset")
@login_required
def reset_parent_link(sid):
    ParentLink.query.filter_by(student_id=sid,enabled=True).update({"enabled":False})
    row=ParentLink(student_id=sid,token=secrets.token_urlsafe(32),enabled=True)
    db.session.add(row);db.session.commit()
    base_url,scope=share_base_info()
    warning=None
    if scope=="lan":
        warning="이 링크는 현재 같은 와이파이에 연결된 기기에서만 열립니다. 집 등 외부에서 보려면 온라인 서버 주소가 필요합니다."
    elif scope=="local_only":
        warning="현재 외부에서 열 수 있는 공유 주소를 만들 수 없습니다."
    return jsonify({"url":base_url+"/p/"+row.token,"token":row.token,"scope":scope,"warning":warning})

@app.get("/p/<token>")
def parent_report(token):
    link=ParentLink.query.filter_by(token=token,enabled=True).first()
    if not link:abort(404)
    s=db.session.get(Student,link.student_id)
    if not s or not s.active:abort(404)
    measurements=[]
    for m in Measurement.query.filter_by(student_id=s.id).order_by(Measurement.measured_at,Measurement.id).all():
        measurements.append({
            "id":m.id,"student_id":m.student_id,"measured_at":m.measured_at,
            "coach_name":m.coach_name,"condition":m.condition,"mode":m.mode,
            "scores":json.loads(m.scores_json),"metrics":json.loads(m.metrics_json or "{}")
        })
    return render_template("parent.html",student={
        "id":s.id,"name":s.name,"grade":s.grade
    },measurements=measurements,assessments=ASSESSMENTS)

@app.post("/api/change-password")
@login_required
def change_password():
    d=request.get_json(force=True)
    new=d.get("new_password","")
    if len(new)<10:return jsonify({"error":"새 비밀번호는 10자 이상으로 설정해 주세요."}),400
    user=db.session.get(User,session["user_id"])
    if not user or not check_password_hash(user.password_hash,d.get("old_password","")):
        return jsonify({"error":"현재 비밀번호가 맞지 않습니다."}),400
    user.password_hash=generate_password_hash(new);db.session.commit()
    return jsonify({"ok":True})



@app.get("/api/diagnostics")
@login_required
def diagnostics():
    try:
        total=Student.query.count()
        db.session.execute(db.text("SELECT 1"))
        return jsonify({
            "ok":True,
            "database":"정상",
            "student_count":total,
            "database_url_type":"PostgreSQL" if DATABASE_URL.startswith("postgres") else "SQLite"
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"ok":False,"database":"오류","detail":str(e)}),500

@app.get("/api/export")
@login_required
def export_backup():
    data={
        "exported_at":datetime.utcnow().isoformat()+"Z",
        "students":[{
            "id":s.id,"name":s.name,"birth":s.birth,"grade":s.grade,
            "start_date":s.start_date,"memo":s.memo,"active":s.active
        } for s in Student.query.order_by(Student.id).all()],
        "measurements":[{
            "id":m.id,"student_id":m.student_id,"measured_at":m.measured_at,
            "coach_name":m.coach_name,"condition":m.condition,"mode":m.mode,
            "scores":json.loads(m.scores_json),"metrics":json.loads(m.metrics_json or "{}")
        } for m in Measurement.query.order_by(Measurement.id).all()]
    }
    return jsonify(data)


@app.get("/ready")
def ready():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"ok":True,"database":"ready"})
    except Exception:
        db.session.rollback()
        return jsonify({"ok":False,"database":"unavailable"}),503

@app.get("/health")
def health():
    return jsonify({"ok":True,"database":"connected"})

init_db()

if __name__=="__main__":
    port=int(os.environ.get("PORT","5000"))
    app.run(host="0.0.0.0",port=port,debug=False)
