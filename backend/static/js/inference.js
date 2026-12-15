document.addEventListener("DOMContentLoaded", function () {
    const imageInput = document.getElementById("imageInput");
    const fileBtn = document.getElementById("fileBtn");
    const inferBtn = document.getElementById("inferBtn");
    const inferHint = document.getElementById("inferHint");

    const imagePreview = document.getElementById("imagePreview");
    const imagePlaceholder = document.getElementById("imagePlaceholder");
    const fileName = document.getElementById("fileName");
    const resultBox = document.getElementById("resultBox");

    // ------------------------------
    // ② 버튼 켜고 끄기
    // - 이미지를 불러왔을 때만 사용 가능
    //   (로그인은 auth.js 가 확인 → 안 했으면 이 화면에 들어올 수 없음)
    // ------------------------------
    function insp_update_infer_button() {
        const hasImage = imageInput.files.length > 0;
        inferBtn.disabled = !hasImage;
        inferHint.textContent = hasImage ? "" : "파일 불러오기로 이미지를 먼저 선택해주세요.";
    }

    // ------------------------------
    // ⑤ 파일 불러오기 → 숨겨둔 파일 선택창 열기
    // ------------------------------
    fileBtn.addEventListener("click", function insp_open_file_dialog() {
        imageInput.click();
    });

    // ------------------------------
    // ① 자리에 미리보기
    // ------------------------------
    imageInput.addEventListener("change", function insp_preview_image() {
        const file = imageInput.files[0];

        if (!file) {
            imagePreview.style.display = "none";
            imagePlaceholder.style.display = "block";
            fileName.textContent = "";
            insp_update_infer_button();
            return;
        }

        const reader = new FileReader();
        reader.onload = function (event) {
            imagePreview.src = event.target.result;
            imagePreview.style.display = "block";
            imagePlaceholder.style.display = "none";
        };
        reader.readAsDataURL(file);

        fileName.textContent = file.name;

        // 새 이미지를 불러오면 이전 결과는 지움
        resultBox.innerHTML = `<p class="muted">AI 추론 버튼을 눌러주세요.</p>`;
        insp_clear_boxes();
        insp_update_infer_button();
    });

    // ------------------------------
    // 결과 표시 (상세 API GET /insp/api/attempts/<id>/ 의 모양)
    // ------------------------------
    function insp_render_result(attempt) {
        const result = attempt.result;

        const badge = result.decision === "NG"
            ? `<span class="badge badge-ng">이물 검출</span>`
            : `<span class="badge badge-ok">정상</span>`;

        const boxItems = result.boxes
            .map((b) => `<li>${b.label} (${com_to_percent(b.confidence)})</li>`)
            .join("");

        resultBox.innerHTML = `
            <p>${badge}</p>
            <p><strong>신뢰도:</strong> ${result.confidence === null ? "-" : com_to_percent(result.confidence)}</p>
            <p><strong>검출 수:</strong> ${result.boxes.length}개</p>
            ${boxItems ? `<ul class="detection-list">${boxItems}</ul>` : ""}
            <p class="muted">파일: ${com_escape_html(attempt.file_name)} · 분석 시간 ${result.inference_ms} ms</p>
        `;
    }

    // ------------------------------
    // 결과 기다리기 (10회차 비동기 Polling)
    // - GET /insp/api/attempts/<id>/ 를 반복 → SUCCESS · FAILED 가 되면 그 상세를 돌려줌
    // - 첫 확인은 0.3초 뒤 (보통 이때 이미 끝나 있음), 그다음부터 1초마다
    // - 60번 물어봐도 안 끝나면 null (쉬는 시간 + 응답 시간이라 약 60초보다 길고, 탭이 뒤에 있으면 브라우저가 타이머를 늦춰서 더 길어짐)
    // ------------------------------
    async function insp_wait_result(attemptId) {
        for (let i = 0; i < 60; i++) {
            await new Promise((resolve) => setTimeout(resolve, i === 0 ? 300 : 1000));   // 처음만 0.3초, 그다음 1초 쉬기

            const { data } = await api.get(`/insp/api/attempts/${attemptId}/`);
            if (data.status === "SUCCESS" || data.status === "FAILED") return data;

            resultBox.innerHTML = `<p class="muted">${data.status === "RUNNING" ? "AI 추론 중입니다..." : "접수됨 · 대기 중입니다..."}</p>`;
        }
        return null;
    }

    // ------------------------------
    // ② AI 추론 (10회차 비동기)
    // POST /insp/api/inference/async/ → 202 접수 (attempt_id) → insp_wait_result 로 결과 기다리기
    // ------------------------------
    inferBtn.addEventListener("click", async function insp_run_inference() {
        const file = imageInput.files[0];

        if (!file) {
            alert("파일 불러오기로 이미지를 먼저 선택해주세요.");
            return;
        }

        inferBtn.disabled = true;
        inferBtn.textContent = "추론 중...";
        resultBox.innerHTML = `<p class="muted">검사를 접수하는 중입니다...</p>`;
        insp_clear_boxes();

        const start = performance.now();   // 로그 : 버튼 클릭 → 접수 응답 · 결과 표시까지 걸린 시간

        try {
            const formData = new FormData();
            formData.append("image", file);

            // FormData 를 보내면 axios 가 multipart/form-data. 접수만 하고 바로 응답 (추론은 Worker 가 함)
            const response = await api.post("/insp/api/inference/async/", formData);
            const attemptId = response.data.attempt_id;
            console.info(`[insp] job_id=${attemptId} http_status=${response.status} accept_ms=${(performance.now() - start).toFixed(1)}`);
            resultBox.innerHTML = `<p class="muted">접수됨 · 대기 중입니다...</p>`;

            const attempt = await insp_wait_result(attemptId);
            console.info(`[insp] job_id=${attemptId} status=${attempt ? attempt.status : "TIMEOUT"} total_ms=${(performance.now() - start).toFixed(1)}`);

            if (!attempt) {
                resultBox.innerHTML = `<p class="error-text">결과가 늦어지고 있습니다. 잠시 뒤 검사 이력에서 확인해주세요.</p>`;
            } else if (attempt.status === "FAILED") {
                resultBox.innerHTML = `<p class="error-text">추론 실패: AI 서버 오류로 검사하지 못했습니다. 잠시 후 다시 시도해주세요.</p>`;
            } else {
                insp_render_result(attempt);
                insp_draw_boxes(attempt.result.boxes);   // ① 사진 위에 박스 (boxes.js)
            }
        } catch (error) {
            console.error(`[insp] http_status=${error.response?.status} duration_ms=${(performance.now() - start).toFixed(1)}`, error.response?.data || error);
            resultBox.innerHTML = `<p class="error-text">추론 실패: ${com_get_error_message(error)}</p>`;
        } finally {
            inferBtn.textContent = "AI 추론";
            insp_update_infer_button();

            // 검사 이력(history.js)에 알림 → 목록 새로고침
            document.dispatchEvent(new CustomEvent("inference:done"));
        }
    });
});
