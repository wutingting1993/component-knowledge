package com.cmbchina.application.knowledge.api.dto.maintenance;

import javax.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.Setter;

/** 页面登记请求。 */
@Getter
@Setter
public class PageRegistrationRequest {
    @NotBlank
    private String systemCode;
    @NotBlank
    private String projectCode;
    @NotBlank
    private String pagePath;
    private String serviceCode;
    private String serviceType;
    private String localPath;
    private String pageName;
    private String pageDescription;
}
