document.addEventListener("DOMContentLoaded", function () {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");

    const signupBtn = document.getElementById("signupBtn");
    const loginBtn = document.getElementById("loginBtn");
    const logoutBtn = document.getElementById("logoutBtn");

    const loginBox = document.getElementById("loginBox");
    const userBox = document.getElementById("userBox");
    const userName = document.getElementById("userName");

    // ------------------------------
    // 로그인 상태에 따라 화면 바꾸기
    // ------------------------------
    function renderAuth(isAuthenticated, username = "") {
        if (isAuthenticated) {
            loginBox.style.display = "none";
            userBox.style.display = "block";
            userName.textContent = username;
        } else {
            loginBox.style.display = "block";
            userBox.style.display = "none";
            userName.textContent = "";
        }

        // inference.js 에 알림 → ② 버튼 켜고 끄기
        notifyAuthChanged(isAuthenticated, username);
    }

    // ID / PW 입력값 가져오기 (비어 있으면 null)
    function getIdPw() {
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return null;
        }
        return { username, password };
    }

    // 브라우저에 저장한 JWT 지우기 (로그아웃 · 토큰이 쓸모없을 때)
    function clearTokens() {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
    }

    // ------------------------------
    // 로그인 상태 확인 (화면이 열릴 때 · 로그인 직후)
    // GET /accounts/api/me/  ← api.js 가 Access Token 을 헤더에 붙여서 보냄
    // - 토큰이 없으면 요청하지 않고 로그인 전 화면
    // - 토큰이 만료 · 위조면 401 → 토큰 지우고 로그인 전 화면
    // ------------------------------
    async function checkLogin() {
        if (!localStorage.getItem("access_token")) {
            renderAuth(false);
            return;
        }

        try {
            const response = await api.get("/accounts/api/me/");
            renderAuth(true, response.data.username);
        } catch (error) {
            console.error("로그인 상태 확인 실패:", error.response?.data || error);
            clearTokens();
            renderAuth(false);
        }
    }

    // ------------------------------
    // ③ 회원가입
    // POST /accounts/api/signup/
    // ------------------------------
    signupBtn.addEventListener("click", async function () {
        const payload = getIdPw();
        if (!payload) return;

        try {
            await api.post("/accounts/api/signup/", payload);
            alert("회원가입이 완료되었습니다. 로그인 버튼을 눌러주세요.");
        } catch (error) {
            console.error("회원가입 실패:", error.response?.data || error);
            alert("회원가입 실패: " + getErrorMessage(error));
        }
    });

    // ------------------------------
    // ④ 로그인 (JWT 발급)
    // POST /accounts/api/token/ → { access, refresh }
    // ------------------------------
    async function doLogin() {
        const payload = getIdPw();
        if (!payload) return;

        try {
            const response = await api.post("/accounts/api/token/", payload);

            // 출입증(access) · 갱신권(refresh)을 브라우저에 저장
            localStorage.setItem("access_token", response.data.access);
            localStorage.setItem("refresh_token", response.data.refresh);

            passwordInput.value = "";
            await checkLogin();   // 저장한 토큰으로 내 정보(이름)를 받아 화면 표시
        } catch (error) {
            console.error("로그인 실패:", error.response?.data || error);
            // 401 = ID · PW 가 틀림 (Simple JWT 기본 문구는 영어라 한국어로 표시)
            const message = error.response?.status === 401
                ? "아이디 또는 비밀번호가 올바르지 않습니다."
                : getErrorMessage(error);
            alert("로그인 실패: " + message);
        }
    }

    loginBtn.addEventListener("click", doLogin);

    // PW 입력칸에서 Enter 키 → 로그인
    passwordInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
            doLogin();
        }
    });

    // ------------------------------
    // 로그아웃 (JWT : 브라우저의 토큰만 지움, 서버 요청 없음)
    // ------------------------------
    logoutBtn.addEventListener("click", function () {
        clearTokens();
        renderAuth(false);
    });

    checkLogin();
});