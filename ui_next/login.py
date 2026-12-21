"""The sign-in page. app.py calls gate() right after data.start(): signed in -> the app runs, otherwise only the form shows.
A person stays signed in for 14 days: the browser keeps a random token in a cookie, the database keeps only its hash.
CE_LOGIN=off in .env removes the page (a private PC only)."""
import html

import streamlit as st

import data
from style import MARK, icon

COOKIE, DAYS = "ce_session", 14
CSS = """<style>
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"]{display:none!important;}
.st-key-login{max-width:400px;width:100%;margin:11vh auto 0;padding:30px 32px 28px;background:var(--bg);border:1px solid var(--line);
  border-radius:16px;box-shadow:var(--lift);gap:14px;}
.st-key-login .brand{padding:0;margin:0 0 20px;height:40px;}
.st-key-login [data-testid="stForm"]{border:0;padding:0;}
.st-key-login [data-testid="stFormSubmitButton"],.st-key-login [data-testid="stFormSubmitButton"] button{width:100%;}
.st-key-login [data-testid="stFormSubmitButton"]{margin-top:6px;}
</style>"""


def _cookie_js(token):
    """Set (token) or remove (None) the cookie, from the page itself (st.html runs the script in the page)."""
    value, age = (token, DAYS * 86400) if token else ("", 0)
    return ("<script>document.cookie='" + f"{COOKIE}={value}; Max-Age={age}; Path=/; SameSite=Lax'"
            "+(location.protocol==='https:'?'; Secure':'');</script>")


def _stored_token():
    """This tab's token if it signed in or out here, else the cookie the browser sent when the page opened."""
    if "auth_token" in st.session_state:
        return st.session_state["auth_token"]
    try:
        return st.context.cookies.get(COOKIE)
    except Exception:  # no cookie access (a test run): the person simply signs in
        return None


def gate():
    """-> the signed-in name, or '' when sign-in is off. Stops the page (st.stop) while nobody is signed in."""
    if not data.login_on():
        return ""
    if st.session_state.pop("signing_out", False):
        data.end_session(_stored_token())
        st.session_state["auth_token"] = ""  # this tab ignores the cookie it was opened with
        st.session_state["cookie_token"] = ""  # the browser forgets the cookie
    user = data.session_user(_stored_token())
    if user:
        if st.session_state.get("cookie_token"):
            st.html(_cookie_js(st.session_state["cookie_token"]), unsafe_allow_javascript=True)
        return user
    if "cookie_token" in st.session_state:  # just signed out: remove the cookie, then show the form
        st.html(_cookie_js(None), unsafe_allow_javascript=True)
        st.session_state.pop("cookie_token")
    form()
    st.stop()


def form():
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="login"):
        st.markdown(f'<div class="brand">{MARK}CE Coach</div>', unsafe_allow_html=True)
        st.markdown('<h1 class="title" style="font-size:26px!important">Sign in</h1>'
                    '<p class="meta" style="margin:8px 0 14px">Use the name and password your admin gave you.</p>', unsafe_allow_html=True)
        with st.form("signin", border=False):
            name = st.text_input("Name", key="login_name", autocomplete="username")
            password = st.text_input("Password", type="password", key="login_password", autocomplete="current-password")
            go = st.form_submit_button("Sign in", type="primary")
        if go:
            try:
                saved = data.sign_in(name, password)
            except data.SignInError as ex:
                st.markdown(f'<div class="callout h-rose" role="alert">{icon("circle-alert", 18)}<span>{html.escape(str(ex))}</span></div>',
                            unsafe_allow_html=True)
            else:
                token = data.start_session(saved)
                st.session_state["auth_token"] = st.session_state["cookie_token"] = token
                st.rerun()
        elif not data.has_users():
            st.markdown('<p class="meta">Nobody has an account yet. On the computer that runs this app, make the first one: '
                        '<code>users.bat add NAME</code> (Windows) or <code>python app/manage_users.py add NAME</code>.</p>',
                        unsafe_allow_html=True)


def _sign_out():
    st.session_state["signing_out"] = True


def sidebar(user):
    """Who is signed in, the Sign out button, and today's Gemini spending against the cap."""
    spend = data.spend_text()
    if not (user or spend):
        return
    with st.container(key="account"):
        st.markdown('<p class="navlabel">Account</p>', unsafe_allow_html=True)
        if user:
            st.markdown(f'<p class="meta">Signed in as <b>{html.escape(user)}</b></p>', unsafe_allow_html=True)
        if spend:
            st.markdown(f'<p class="meta">Gemini: {html.escape(spend)}</p>', unsafe_allow_html=True)
        if user:
            st.button("Sign out", key="sign_out", type="tertiary", on_click=_sign_out)
