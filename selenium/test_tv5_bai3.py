from __future__ import annotations
import os, re, time, html, secrets, subprocess
from pathlib import Path
from datetime import datetime
import pytest, requests
import pymysql

ROOT = Path(__file__).resolve().parent
BASE_URL = os.getenv('BASE_URL', 'http://127.0.0.1:8000').rstrip('/')
DEFAULT_USER = os.getenv('TV5_USER', 'sv001')
DEFAULT_PASS = os.getenv('TV5_PASS', 'Lab@12345')


def env_values():
    p = ROOT / '.env'
    if not p.exists():
        p = ROOT.parent / '.env'
    if not p.exists():
        raise RuntimeError('Không tìm thấy .env ở thư mục dự án hoặc thư mục cha.')
    out = {}
    for line in p.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        k, v = line.split('=', 1)
        v = v.strip().strip('"').strip("'")
        out[k.strip()] = v
    return out


def db_connect():
    e = env_values()
    return pymysql.connect(host=e.get('DB_HOST','127.0.0.1'), port=int(e.get('DB_PORT','3306')),
        user=e.get('DB_USERNAME','root'), password=e.get('DB_PASSWORD',''),
        database=e.get('DB_DATABASE','software_testing_lab_selenium'), charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor, autocommit=True)


def query(sql, args=()):
    c = db_connect()
    try:
        with c.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally: c.close()


def execute(sql, args=()):
    c = db_connect()
    try:
        with c.cursor() as cur:
            cur.execute(sql, args)
            return cur.lastrowid
    finally: c.close()


def token_from(s):
    r = s.get(BASE_URL + '/login', timeout=15)
    r.raise_for_status()
    m = re.search(r'<meta[^>]+name=["\']csrf-token["\'][^>]+content=["\']([^"\']+)', r.text, re.I)
    if not m:
        m = re.search(r'name=["\']_token["\'][^>]+value=["\']([^"\']+)', r.text, re.I)
    assert m, 'Không tìm thấy CSRF token trong trang login.'
    return m.group(1)


def login(username=DEFAULT_USER, password=DEFAULT_PASS):
    s = requests.Session()
    t = token_from(s)
    r = s.post(BASE_URL + '/login', data={'_token':t,'login':username,'password':password},
               allow_redirects=True, timeout=20)
    assert '/dashboard' in r.url, f'Đăng nhập thất bại: URL={r.url}; kiểm tra tài khoản/mật khẩu.'
    return s


def page(s, path):
    r = s.get(BASE_URL + path, timeout=20)
    assert r.status_code == 200, f'GET {path} trả HTTP {r.status_code}'
    return r.text


def post_form(s, path, data, method='POST'):
    body = page(s, '/dashboard')
    m = re.search(r'<meta[^>]+name=["\']csrf-token["\'][^>]+content=["\']([^"\']+)', body, re.I)
    assert m, 'Không lấy được CSRF token sau đăng nhập.'
    payload = dict(data); payload['_token'] = m.group(1)
    if method != 'POST': payload['_method'] = method
    return s.post(BASE_URL + path, data=payload, allow_redirects=True, timeout=20)


def clean_text(raw):
    raw = re.sub(r'<script\b.*?</script>', ' ', raw, flags=re.I|re.S)
    raw = re.sub(r'<style\b.*?</style>', ' ', raw, flags=re.I|re.S)
    return html.unescape(re.sub(r'<[^>]+>', ' ', raw)).replace('\xa0',' ').strip()


def alert_text(raw, cls):
    m = re.search(r'<[^>]+class=["\'][^"\']*\b'+re.escape(cls)+r'\b[^"\']*["\'][^>]*>(.*?)</(?:div|p|span)>', raw, re.I|re.S)
    return clean_text(m.group(1)) if m else ''


def change_password(s, current, new, confirm=None):
    return post_form(s, '/profile/password', {'current_password':current,'password':new,
                     'password_confirmation':new if confirm is None else confirm}, 'PUT')


def reset_default_password(s, current):
    # Restore only the test account used by the assignment.
    r = change_password(s, current, DEFAULT_PASS, DEFAULT_PASS)
    assert 'Mật khẩu đã được thay đổi' in r.text or 'success' in r.text.lower(), \
        'Không khôi phục được mật khẩu mặc định; cần khôi phục thủ công trước khi chạy lại.'


@pytest.fixture(scope='session', autouse=True)
def app_and_db_ready():
    assert requests.get(BASE_URL + '/login', timeout=10).status_code == 200, 'Laravel chưa chạy tại '+BASE_URL
    c = db_connect(); c.close()

@pytest.fixture
def auth():
    return login()

@pytest.fixture
def runner():
    """Create an isolated student; user deletion cascades its registrations/invoices."""
    suffix = secrets.token_hex(4)
    username = 'tv5run' + suffix
    email = username + '@example.test'
    student_code = ('T5' + suffix.upper())[:20]
    # Generate Laravel-compatible bcrypt hash through PHP installed with the project.
    try:
        hashed = subprocess.check_output(['php','-r', 'echo password_hash("Tv5Run@123", PASSWORD_BCRYPT);'],
                                          cwd=ROOT, text=True, timeout=10).strip()
    except Exception as ex:
        pytest.fail('Không tạo được bcrypt hash bằng PHP. Hãy chạy pytest từ môi trường có PHP trong PATH: '+str(ex))
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    uid = execute("INSERT INTO users (name,username,email,password,role,status,failed_login_count,created_at,updated_at) VALUES (%s,%s,%s,%s,'student','active',0,%s,%s)",
                  ('TV5 Test Runner',username,email,hashed,now,now))
    sid = execute("INSERT INTO students (user_id,student_code,full_name,department,cohort,email,credit_balance,preferred_contact_method,created_at,updated_at) VALUES (%s,%s,%s,%s,%s,%s,0,'email',%s,%s)",
                  (uid,student_code,'TV5 Test Runner','TEST','2026',email,now,now))
    try:
        yield {'username':username,'password':'Tv5Run@123','user_id':uid,'student_id':sid}
    finally:
        execute('DELETE FROM users WHERE id=%s', (uid,))


def reg_ids(student_id, section_id):
    rows = query("SELECT id,status FROM registrations WHERE student_id=%s AND section_id=%s ORDER BY id DESC", (student_id,section_id))
    return rows


def register(s, section_id):
    return post_form(s, f'/sections/{section_id}/register', {'request_id':'tv5-'+secrets.token_hex(8)})


def count_active(section_id):
    return query("SELECT COUNT(*) n FROM registrations WHERE section_id=%s AND status='active'", (section_id,))[0]['n']

# ------------------------------ PWD: 16 cases ------------------------------
def test_TC_PWD_001_wrong_current_password_is_rejected(auth):
    r=change_password(auth,'WrongCurrent@1','NewPass@123','NewPass@123')
    assert 'Mật khẩu đã được thay đổi' not in r.text and ('current_password' in r.text or 'mật khẩu hiện tại' in clean_text(r.text).lower())

def test_TC_PWD_002_password_without_digits_rejected(auth):
    r=change_password(auth,DEFAULT_PASS,'Abcdefgh','Abcdefgh')
    assert 'Mật khẩu đã được thay đổi' not in r.text and ('password' in r.text or 'số' in clean_text(r.text).lower())

def test_TC_PWD_003_valid_password_change_and_restore(auth):
    new='Tv5Valid@123'
    try:
        r=change_password(auth,DEFAULT_PASS,new,new)
        assert 'Mật khẩu đã được thay đổi' in r.text
        row=query('SELECT password FROM users WHERE username=%s',(DEFAULT_USER,))[0]
        assert row['password'] != new and len(row['password']) >= 50
        # Laravel redirects to dashboard after successful password update; verify session separately in TC_PWD_013.
        assert r.status_code == 200 and '/login' not in r.url
    finally:
        reset_default_password(auth,new)

def test_TC_PWD_004_blank_current_password_rejected(auth):
    r=change_password(auth,'','NewPass@123','NewPass@123')
    assert 'Mật khẩu đã được thay đổi' not in r.text

def test_TC_PWD_005_digits_only_password_rejected(auth):
    r=change_password(auth,DEFAULT_PASS,'12345678','12345678')
    assert 'Mật khẩu đã được thay đổi' not in r.text

def test_TC_PWD_006_seven_characters_rejected(auth):
    r=change_password(auth,DEFAULT_PASS,'Abc1234','Abc1234')
    assert 'Mật khẩu đã được thay đổi' not in r.text

def test_TC_PWD_007_exactly_eight_characters_accepted(auth):
    new='Abc12345'
    try:
        r=change_password(auth,DEFAULT_PASS,new,new); assert 'Mật khẩu đã được thay đổi' in r.text
    finally: reset_default_password(auth,new)

def test_TC_PWD_008_exactly_sixty_four_characters_accepted(auth):
    new='A'*32+'b'*31+'1'
    try:
        r=change_password(auth,DEFAULT_PASS,new,new); assert 'Mật khẩu đã được thay đổi' in r.text
    finally: reset_default_password(auth,new)

def test_TC_PWD_009_sixty_five_characters_rejected(auth):
    new='A'*64+'1'
    r=change_password(auth,DEFAULT_PASS,new,new)
    if 'Mật khẩu đã được thay đổi' in r.text:
        reset_default_password(auth,new)
        pytest.fail('BUG: backend chấp nhận mật khẩu 65 ký tự, trái giới hạn 8–64 hiển thị trên giao diện.')
    assert r.status_code == 200

def test_TC_PWD_010_confirmation_mismatch_rejected(auth):
    r=change_password(auth,DEFAULT_PASS,'NewPass@123','NewPass@124')
    assert 'Mật khẩu đã được thay đổi' not in r.text

def test_TC_PWD_011_same_as_current_rejected(auth):
    r=change_password(auth,DEFAULT_PASS,DEFAULT_PASS,DEFAULT_PASS)
    assert 'Mật khẩu đã được thay đổi' not in r.text

def test_TC_PWD_012_blank_new_password_rejected(auth):
    r=change_password(auth,DEFAULT_PASS,'','')
    assert 'Mật khẩu đã được thay đổi' not in r.text

def test_TC_PWD_013_current_session_remains_after_change(auth):
    new='Tv5Session@13'
    try:
        r=change_password(auth,DEFAULT_PASS,new,new); assert 'Mật khẩu đã được thay đổi' in r.text
        p=auth.get(BASE_URL+'/profile',timeout=15); assert p.status_code==200 and '/login' not in p.url
    finally: reset_default_password(auth,new)

def test_TC_PWD_014_other_session_is_terminated(auth):
    second=login()
    new='Tv5Session@14'
    try:
        r=change_password(auth,DEFAULT_PASS,new,new); assert 'Mật khẩu đã được thay đổi' in r.text
        p=second.get(BASE_URL+'/dashboard',timeout=15)
        assert '/login' in p.url, 'Phiên đăng nhập thứ hai vẫn truy cập được sau khi đổi mật khẩu.'
    finally:
        reset_default_password(auth,new); second.close()

def test_TC_PWD_015_old_password_rejected_new_password_accepted(auth):
    new='Tv5New@015'
    try:
        r=change_password(auth,DEFAULT_PASS,new,new); assert 'Mật khẩu đã được thay đổi' in r.text
        old=login(DEFAULT_USER,DEFAULT_PASS) if False else requests.Session()
        old_token=token_from(old); oldr=old.post(BASE_URL+'/login',data={'_token':old_token,'login':DEFAULT_USER,'password':DEFAULT_PASS},allow_redirects=True)
        assert '/login' in oldr.url
        new_s=login(DEFAULT_USER,new); assert '/dashboard' in new_s.get(BASE_URL+'/dashboard').url
    finally: reset_default_password(auth,new)

def test_TC_PWD_016_password_is_hashed_in_database(auth):
    row=query('SELECT password FROM users WHERE username=%s',(DEFAULT_USER,))[0]
    assert row['password'] != DEFAULT_PASS and (row['password'].startswith('$2y$') or row['password'].startswith('$argon2'))

# ------------------------------ CS: 14 cases -------------------------------
def section_rows(raw):
    m=re.search(r'<tbody[^>]*>(.*?)</tbody>',raw,re.I|re.S)
    if not m: return []
    return [clean_text(x) for x in re.findall(r'<tr[^>]*>(.*?)</tr>',m.group(1),re.I|re.S)]

def test_TC_CS_001_only_published_active_term_sections(auth):
    rows=section_rows(page(auth,'/sections'))
    assert rows and all('TEST-RG01' not in x for x in rows)

def test_TC_CS_002_draft_section_excluded(auth):
    assert 'TEST-RG01' not in clean_text(page(auth,'/sections'))

def test_TC_CS_003_inactive_term_section_excluded(auth):
    assert 'TEST-RG01-INACTIVE' not in clean_text(page(auth,'/sections'))

def test_TC_CS_004_active_term_heading_once(auth):
    text=clean_text(page(auth,'/sections'))
    assert text.count('HK1-2026') == 1 or text.count('Học kỳ 1') == 1

def test_TC_CS_005_section_row_metadata_matches_database(auth):
    raw=page(auth,'/sections'); rows=section_rows(raw)
    db=query("SELECT cs.section_code,c.code,c.name,c.credits,cs.weekday,cs.start_time,cs.end_time,cs.capacity FROM course_sections cs JOIN courses c ON c.id=cs.course_id JOIN terms t ON t.id=cs.term_id WHERE cs.status='published' AND t.is_active=1 ORDER BY cs.section_code LIMIT 10")
    assert db, 'Không có fixture lớp published ở học kỳ active.'
    for x in db:
        assert any(x['section_code'] in row and x['name'] in row and str(x['credits']) in row for row in rows), f'Thiếu/sai dữ liệu lớp {x["section_code"]}'

def test_TC_CS_006_active_registration_count_bg101_is_five(auth):
    row=query("SELECT COUNT(*) n FROM registrations r JOIN course_sections s ON s.id=r.section_id WHERE s.section_code='BG101-01' AND r.status='active'")[0]
    assert row['n']==5, f'Sĩ số DB BG101-01 đang là {row["n"]}, kỳ vọng 5.'
    raw=clean_text(page(auth,'/sections')); assert re.search(r'BG101-01.*?5\s*/\s*99',raw,re.S)

def test_TC_CS_007_bg101_has_available_seats(auth):
    rows=section_rows(page(auth,'/sections')); row=next((x for x in rows if 'BG101-01' in x),'')
    assert row and 'Còn chỗ' in row and '5/99' in row.replace(' ','')

def test_TC_CS_008_search_by_section_code(auth):
    rows=section_rows(page(auth,'/sections?q=BG101-01'))
    assert any('BG101-01' in x for x in rows)

def test_TC_CS_009_search_by_course_code(auth):
    x=query("SELECT c.code FROM courses c JOIN course_sections s ON s.course_id=c.id WHERE s.section_code='BG101-01'")[0]['code']
    rows=section_rows(page(auth,'/sections?q='+requests.utils.quote(x)))
    assert any('BG101-01' in r for r in rows), f'Tìm theo mã môn {x} không trả BG101-01.'

def test_TC_CS_010_search_by_course_name(auth):
    x=query("SELECT c.name FROM courses c JOIN course_sections s ON s.course_id=c.id WHERE s.section_code='BG101-01'")[0]['name']
    rows=section_rows(page(auth,'/sections?q='+requests.utils.quote(x)))
    assert any('BG101-01' in r for r in rows), f'Tìm theo tên môn {x} không trả BG101-01.'

def test_TC_CS_011_nonexistent_search_returns_empty(auth):
    rows=section_rows(page(auth,'/sections?q=XYZ_KHONGTONTAI_999'))
    assert not any('XYZ_KHONGTONTAI_999' in r for r in rows)
    assert not rows or 'Không tìm thấy lớp phù hợp' in ' '.join(rows)

def test_TC_CS_012_clear_filter_restores_original_list(auth):
    before=section_rows(page(auth,'/sections')); after=section_rows(page(auth,'/sections?q=XYZ_KHONGTONTAI_999'))
    assert len(before)>0 and len(after)==1 and 'Không tìm thấy' in after[0]
    cleared=section_rows(page(auth,'/sections'))
    assert len(cleared)==len(before)

def test_TC_CS_013_full_class_shows_full_and_disabled(auth):
    raw=page(auth,'/sections?q=TEST-RG02-FULL')
    assert 'TEST-RG02-FULL' in raw and 'Đã đầy' in clean_text(raw)
    m=re.search(r'<tr[^>]*>.*?TEST-RG02-FULL.*?</tr>',raw,re.I|re.S)
    assert m and re.search(r'<button[^>]*disabled',m.group(0),re.I), 'Nút đăng ký lớp đầy chưa bị disabled.'

def test_TC_CS_014_exactly_one_free_seat_available(auth):
    row=query("SELECT cs.capacity,(SELECT COUNT(*) FROM registrations r WHERE r.section_id=cs.id AND r.status='active') n FROM course_sections cs WHERE cs.section_code='HP101'")[0]
    assert row['capacity']-row['n']==1, f'HP101 không còn đúng một chỗ: {row["n"]}/{row["capacity"]}'
    raw=page(auth,'/sections?q=HP101')
    assert 'Còn chỗ' in clean_text(raw) and re.search(r'<button[^>]*>Đăng ký</button>',raw,re.I)

# ------------------------------ RG: 13 cases -------------------------------
def runner_session(runner): return login(runner['username'],runner['password'])

def test_TC_RG_001_full_class_registration_rejected(runner):
    s=runner_session(runner); before=count_active(13)
    r=register(s,13)
    assert 'REG_CAPACITY_FULL' in r.text and count_active(13)==before

def test_TC_RG_002_duplicate_registration_rejected(runner):
    s=runner_session(runner); r1=register(s,6); assert 'Đăng ký học phần thành công' in r1.text
    before=len(reg_ids(runner['student_id'],6)); r2=register(s,6)
    assert 'REG_DUPLICATE' in r2.text and len(reg_ids(runner['student_id'],6))==before

def test_TC_RG_003_available_class_registration_success_and_invoice_sync(runner):
    s=runner_session(runner); before=count_active(6); r=register(s,6)
    assert 'Đăng ký học phần thành công' in r.text
    assert count_active(6)==before+1 and reg_ids(runner['student_id'],6)[0]['status']=='active'
    inv=query('SELECT total_amount FROM invoices WHERE student_id=%s AND term_id=1',(runner['student_id'],))
    assert inv, 'Không tạo/cập nhật hóa đơn sau đăng ký.'
    assert 'HP101' in clean_text(page(s,'/registrations'))

def test_TC_RG_004_enrolled_list_is_active_semester_only(runner):
    s=runner_session(runner); register(s,6)
    text=clean_text(page(s,'/registrations'))
    # The UI renders the semester's human-readable title, not the DB code HK1-2026.
    assert 'Học kỳ 1 năm học 2026–2027' in text and 'HP101' in text and 'TEST-RG01-INACTIVE' not in text

def test_TC_RG_005_cancel_success_and_invoice_sync(runner):
    s=runner_session(runner); register(s,6)
    rid=reg_ids(runner['student_id'],6)[0]['id']; before=count_active(6)
    r=post_form(s,f'/registrations/{rid}',{},'DELETE')
    assert 'Đã hủy đăng ký' in r.text
    assert count_active(6)==before-1
    assert query('SELECT status FROM registrations WHERE id=%s',(rid,))[0]['status']=='cancelled'
    assert query('SELECT id FROM invoices WHERE student_id=%s AND term_id=1',(runner['student_id'],))

def test_TC_RG_006_cancel_already_cancelled_rejected_without_change(runner):
    s=runner_session(runner); register(s,6); rid=reg_ids(runner['student_id'],6)[0]['id']
    post_form(s,f'/registrations/{rid}',{},'DELETE'); before=count_active(6)
    r=post_form(s,f'/registrations/{rid}',{},'DELETE')
    assert 'REG_ALREADY_CANCELLED' in r.text and count_active(6)==before

def test_TC_RG_007_full_class_error_message_is_meaningful(runner):
    s=runner_session(runner); r=register(s,13); text=clean_text(r.text)
    assert 'REG_CAPACITY_FULL' in text and 'đủ sĩ số' in text.lower()

def test_TC_RG_008_draft_class_registration_rejected(runner):
    s=runner_session(runner); r=register(s,10)
    assert 'REG_NOT_PUBLISHED' in r.text

def test_TC_RG_009_cancelled_registration_error_message(runner):
    s=runner_session(runner); register(s,6); rid=reg_ids(runner['student_id'],6)[0]['id']
    post_form(s,f'/registrations/{rid}',{},'DELETE'); r=post_form(s,f'/registrations/{rid}',{},'DELETE')
    assert 'REG_ALREADY_CANCELLED' in r.text and 'đã được hủy' in clean_text(r.text).lower()

def test_TC_RG_010_registration_after_closed_window_rejected(runner):
    old=query('SELECT is_active FROM terms WHERE id=3')[0]['is_active']
    execute('UPDATE terms SET is_active=1 WHERE id=3')
    try:
        s=runner_session(runner); r=register(s,12)
        assert 'REG_TERM_CLOSED' in r.text
    finally: execute('UPDATE terms SET is_active=%s WHERE id=3',(old,))

def test_TC_RG_011_unpublished_class_registration_rejected(runner):
    s=runner_session(runner); r=register(s,10)
    assert 'REG_NOT_PUBLISHED' in r.text

def test_TC_RG_012_unpublished_class_does_not_create_registration(runner):
    s=runner_session(runner); before=reg_ids(runner['student_id'],10)
    r=register(s,10)
    assert 'REG_NOT_PUBLISHED' in r.text and reg_ids(runner['student_id'],10)==before

def test_TC_RG_013_one_seat_left_registration_success(runner):
    s=runner_session(runner); row=query("SELECT capacity,(SELECT COUNT(*) FROM registrations r WHERE r.section_id=cs.id AND r.status='active') n FROM course_sections cs WHERE id=6")[0]
    assert row['capacity']-row['n']==1, f'HP101 không còn đúng một chỗ: {row["n"]}/{row["capacity"]}'
    before=count_active(6); r=register(s,6)
    assert 'Đăng ký học phần thành công' in r.text and count_active(6)==before+1


def test_TC_RG_014_inactive_term_registration_rejected_without_change(runner):
    s = runner_session(runner)
    section_id = 11
    before = reg_ids(runner['student_id'], section_id)

    r = register(s, section_id)

    after = reg_ids(runner['student_id'], section_id)
    assert 'REG_TERM_INACTIVE' in r.text
    assert 'Học kỳ này không phải học kỳ đăng ký hiện tại.' in clean_text(r.text)
    assert after == before
