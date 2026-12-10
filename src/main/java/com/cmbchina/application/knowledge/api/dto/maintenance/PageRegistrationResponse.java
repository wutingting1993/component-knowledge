package com.cmbchina.application.knowledge.api.dto.maintenance;

import lombok.Builder;
import lombok.Getter;

/** 页面登记结果。 */
@Getter
@Builder
public class PageRegistrationResponse {
    private final Project project;
    private final Service service;
    private final Page page;

    public String getProjectId() {
        return project.getId();
    }

    public String getServiceId() {
        return service.getId();
    }

    public String getPageId() {
        return page.getId();
    }

    /** 已持久化的项目信息。 */
    @Getter
    @Builder
    public static class Project {
        private final String id;
        private final String systemCode;
        private final String projectCode;
        private final boolean reused;
    }

    /** 已持久化的服务信息。 */
    @Getter
    @Builder
    public static class Service {
        private final String id;
        private final String systemCode;
        private final String projectCode;
        private final String serviceCode;
        private final String serviceType;
        private final String localPath;
        private final boolean reused;
    }

    /** 已持久化的页面信息。 */
    @Getter
    @Builder
    public static class Page {
        private final String id;
        private final String systemCode;
        private final String projectCode;
        private final String pagePath;
        private final String name;
        private final String description;
        private final boolean reused;
    }
}
