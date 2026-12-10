// ==============================
// 로그인 화면 (/acc/login/)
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
            await api.get("/acc/api/me/");
            location.replace("/insp/");
            return;
        } catch (error) {
            com_clear_tokens();   // 만료 · 위조된 토큰은 지우고 로그인 화면 그대로
        }
    }

    // ------------------------------
    // 로그인 (JWT 발급)
    // POST /acc/api/token/ → { access, refresh }
    // ------------------------------
    async function acc_login() {
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return;
        }

        try {
            const response = await api.post("/acc/api/token/", { username, password });

            // 출입증(access) · 갱신권(refresh)을 브라우저에 저장
            localStorage.setItem("access_token", response.data.access);
            localStorage.setItem("refresh_token", response.data.refresh);

            location.replace("/insp/");
        } catch (error) {
            console.error("로그인 실패:", error.response?.data || error);
            // 401 = ID · PW 가 틀림 (Simple JWT 기본 문구는 영어라 한국어로 표시)
            const message = error.response?.status === 401
                ? "아이디 또는 비밀번호가 올바르지 않습니다."
                : com_get_error_message(error);
            alert("로그인 실패: " + message);
        }
    }

    document.getElementById("loginBtn").addEventListener("click", acc_login);

    // PW 입력칸에서 Enter 키 → 로그인
    passwordInput.addEventListener("keydown", function acc_login_on_enter(e) {
        if (e.key === "Enter") {
            acc_login();
        }
    });
});