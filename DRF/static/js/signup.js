// ==============================
// 회원가입 화면 (/accounts/signup/)
// POST /accounts/api/signup/ → 201 이면 로그인 화면으로 이동
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");

    async function doSignup() {
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return;
        }

        try {
            await api.post("/accounts/api/signup/", { username, password });
            alert("회원가입이 완료되었습니다. 로그인해주세요.");
            location.href = "/accounts/login/";
        } catch (error) {
            console.error("회원가입 실패:", error.response?.data || error);
            alert("회원가입 실패: " + getErrorMessage(error));   // 예: 이미 사용 중인 아이디입니다.
        }
    }

    document.getElementById("signupBtn").addEventListener("click", doSignup);

    // PW 입력칸에서 Enter 키 → 회원가입
    passwordInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
            doSignup();
        }
    });
});