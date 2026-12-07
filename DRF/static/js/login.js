// ==============================
// 로그인 화면 (/accounts/login/)
// - 로그인 성공 → JWT 저장 → 추론 화면으로 이동
// - 이미 로그인한 상태(토큰 유효)면 바로 추론 화면으로 이동
// ==============================
document.addEventListener("DOMContentLoaded", async function () {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");

    // ------------------------------
    // 이미 로그인했는지 확인 (토큰이 있으면 서버에 유효한지 물어봄)
    // ------------------------------
    if (localStorage.getItem("access_token")) {
        try {
            await api.get("/accounts/api/me/");
            location.replace("/inspections/");
            return;
        } catch (error) {
            clearTokens();   // 만료 · 위조된 토큰은 지우고 로그인 화면 그대로
        }
    }

    // ------------------------------
    // 로그인 (JWT 발급)
    // POST /accounts/api/token/ → { access, refresh }
    // ------------------------------
    async function doLogin() {
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return;
        }

        try {
            const response = await api.post("/accounts/api/token/", { username, password });

            // 출입증(access) · 갱신권(refresh)을 브라우저에 저장
            localStorage.setItem("access_token", response.data.access);
            localStorage.setItem("refresh_token", response.data.refresh);

            location.replace("/inspections/");
        } catch (error) {
            console.error("로그인 실패:", error.response?.data || error);
            // 401 = ID · PW 가 틀림 (Simple JWT 기본 문구는 영어라 한국어로 표시)
            const message = error.response?.status === 401
                ? "아이디 또는 비밀번호가 올바르지 않습니다."
                : getErrorMessage(error);
            alert("로그인 실패: " + message);
        }
    }

    document.getElementById("loginBtn").addEventListener("click", doLogin);

    // PW 입력칸에서 Enter 키 → 로그인
    passwordInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
            doLogin();
        }
    });
});