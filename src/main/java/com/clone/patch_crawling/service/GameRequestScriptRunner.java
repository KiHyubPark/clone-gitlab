package com.clone.patch_crawling.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.concurrent.atomic.AtomicBoolean;

@Slf4j
@Service
public class GameRequestScriptRunner {

    @Value("${game-request.script.python:python3}")
    private String python;

    @Value("${game-request.script.path:scripts/process_game_requests.py}")
    private String scriptRelativePath;

    /** true이면 스크립트가 현재 실행 중 — 중복 실행 방지용 */
    private final AtomicBoolean running = new AtomicBoolean(false);

    /**
     * 스크립트 실행 중 새 요청이 쌓였는지 확인하기 위한 콜백.
     * GameRequestService에서 주입한다 (순환 의존 방지를 위해 Supplier 사용).
     */
    private java.util.function.BooleanSupplier hasPendingChecker = () -> false;

    /**
     * 스크립트 예외 종료 시 PROCESSING 상태 요청을 FAILED로 복구하는 콜백.
     * GameRequestService에서 주입한다.
     */
    private Runnable processingRecovery = () -> {};

    public void setPendingChecker(java.util.function.BooleanSupplier checker) {
        this.hasPendingChecker = checker;
    }

    public void setProcessingRecovery(Runnable recovery) {
        this.processingRecovery = recovery;
    }

    /** 재실행 루프의 최대 반복 횟수 — 무한 루프 방지용 */
    private static final int MAX_RUN_ITERATIONS = 5;

    @Async("scriptExecutor")
    public void trigger() {
        if (!running.compareAndSet(false, true)) {
            log.info("[script] 이미 실행 중 — 이번 트리거 skip (실행 중인 스크립트가 PENDING을 처리함)");
            return;
        }

        try {
            int iterations = 0;
            do {
                runScript();
                iterations++;
                if (hasPendingChecker.getAsBoolean()) {
                    log.info("[script] 실행 후 새 PENDING 감지 — 재실행 ({}/{})", iterations, MAX_RUN_ITERATIONS);
                } else {
                    break;
                }
            } while (iterations < MAX_RUN_ITERATIONS);

            if (iterations >= MAX_RUN_ITERATIONS) {
                log.warn("[script] 최대 재실행 횟수({}) 도달 — 다음 트리거 대기", MAX_RUN_ITERATIONS);
            }
        } finally {
            running.set(false);
        }
    }

    private void runScript() {
        Path scriptPath = Paths.get(scriptRelativePath).toAbsolutePath();
        Path projectRoot = scriptPath.getParent().getParent();
        log.info("[script] 트리거 — {}", scriptPath);

        try {
            ProcessBuilder pb = new ProcessBuilder(python, scriptPath.toString());
            pb.redirectErrorStream(true);
            pb.directory(projectRoot.toFile());

            // 사용자 로컬 bin을 PATH에 보강 (IDE/서비스 실행 환경에서 누락 방지)
            String home = System.getProperty("user.home", "");
            if (!home.isEmpty()) {
                pb.environment().merge("PATH", home + "/.local/bin",
                        (existing, added) -> added + ":" + existing);
            }

            // Python이 파이프에 연결될 때 stdout을 버퍼링하는 문제 방지 — 실시간 로그 출력용
            pb.environment().put("PYTHONUNBUFFERED", "1");

            Process proc = pb.start();

            try (BufferedReader reader = new BufferedReader(
                    new InputStreamReader(proc.getInputStream()))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    log.info("[script] {}", line);
                }
            }

            int exit = proc.waitFor();
            if (exit != 0) {
                log.warn("[script] 비정상 종료 (exit={})", exit);
            } else {
                log.info("[script] 완료");
            }
        } catch (Exception e) {
            log.error("[script] 실행 중 오류 — PROCESSING 요청 복구 시도", e);
            try {
                processingRecovery.run();
            } catch (Exception recoveryEx) {
                log.error("[script] PROCESSING 복구 실패", recoveryEx);
            }
        }
    }
}
