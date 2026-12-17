package com.lgcns.miniproject1.member.dto;

/** 중복 확인 결과. available=true 면 쓸 수 있는 값, false 면 이미 누가 쓰고 있다 */
public record AvailabilityResponse(boolean available) {
}
