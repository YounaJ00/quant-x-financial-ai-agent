package com.quantx.core.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

@JsonIgnoreProperties(ignoreUnknown = true)
public record CoreConflictResponse(Detail detail) {

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Detail(String error, String fromStatus) {}
}
