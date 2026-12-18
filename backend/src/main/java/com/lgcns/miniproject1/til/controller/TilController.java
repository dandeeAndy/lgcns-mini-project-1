package com.lgcns.miniproject1.til.controller;

import java.time.LocalDate;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.lgcns.miniproject1.common.ApiResponse;
import com.lgcns.miniproject1.common.PageResponse;
import com.lgcns.miniproject1.security.SecurityUtil;
import com.lgcns.miniproject1.til.dto.TilDTO;
import com.lgcns.miniproject1.til.service.TilService;

import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;

/**
 * TIL API 5개.
 * 로그인 사용자는 요청 값이 아니라 SecurityUtil.currentMemberId() 로만 얻는다 (CLAUDE.md 6.1).
 */
@RestController
@RequestMapping("/api/tils")
@RequiredArgsConstructor
public class TilController {

    private final TilService tilService;

    // 내 TIL 목록 : GET /api/tils?categoryId=&q=&from=&to=&page=  ( page 는 0부터, 학습 날짜 최신순 10개씩 )
    // from·to 는 학습 날짜 범위(YYYY-MM-DD, 그날 포함). 형식이 틀리면 400
    @GetMapping
    public ResponseEntity<ApiResponse<PageResponse<TilDTO.SimpleResponse>>> getMyTils(
            @RequestParam(name = "categoryId", required = false) Long categoryId,
            @RequestParam(name = "q", required = false) String q,
            @RequestParam(name = "from", required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(name = "to", required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @PageableDefault(size = 10, sort = {"studyDate", "id"}, direction = Sort.Direction.DESC)
            Pageable pageable) {
        Page<TilDTO.SimpleResponse> tils =
                tilService.getMyTils(SecurityUtil.currentMemberId(), categoryId, q, from, to, pageable);
        return ResponseEntity.ok(ApiResponse.ok(PageResponse.from(tils)));
    }

    @GetMapping("/{id}")
    public ResponseEntity<ApiResponse<TilDTO.Response>> getTil(@PathVariable("id") Long id) {
        TilDTO.Response til = tilService.getTil(SecurityUtil.currentMemberId(), id);
        return ResponseEntity.ok(ApiResponse.ok(til));
    }

    @PostMapping
    public ResponseEntity<ApiResponse<TilDTO.Response>> createTil(@Valid @RequestBody TilDTO.Request request) {
        TilDTO.Response createdTil = tilService.createTil(SecurityUtil.currentMemberId(), request);
        return new ResponseEntity<>(ApiResponse.ok(createdTil), HttpStatus.CREATED);
    }

    @PutMapping("/{id}")
    public ResponseEntity<ApiResponse<TilDTO.Response>> updateTil(
            @PathVariable("id") Long id,
            @Valid @RequestBody TilDTO.Request request) {
        TilDTO.Response updatedTil = tilService.updateTil(SecurityUtil.currentMemberId(), id, request);
        return ResponseEntity.ok(ApiResponse.ok(updatedTil));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteTil(@PathVariable("id") Long id) {
        tilService.deleteTil(SecurityUtil.currentMemberId(), id);
        return ResponseEntity.noContent().build();
    }
}
