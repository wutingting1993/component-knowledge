package com.cmbchina.application.knowledge.api.dto.maintenance;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.List;
import java.util.Map;
import lombok.Builder;
import lombok.Getter;
import lombok.Setter;

/** 批量组件登记结果及可选知识基准。 */
@Getter
@Builder
public class ComponentRegistrationResponse {
    private final Map<String, String> componentDatabaseIds;
    private final Map<String, Component> components;
    private final Map<String, Baseline> baselines;

    /** 已持久化的组件信息。 */
    @Getter
    @Builder
    public static class Component {
        private final String id;
        private final String pageId;
        private final String componentId;
        private final String name;
        private final String description;
        private final boolean reused;
    }

    /** 登记时按既有知识基准契约返回的状态。 */
    @Getter
    @Setter
    public static class Baseline {
        private String currentVersionId;
        private Map<String, Object> currentVersion;
        private Map<String, Object> viewedVersion;
        private List<Map<String, Object>> manifest;
        private List<Map<String, Object>> objects;
        private Map<String, Object> context;
        private Map<String, Object> legacyContext;
        private List<String> pendingDraftIds;
        @JsonInclude(JsonInclude.Include.NON_NULL)
        private String sourceRevision;
        @JsonInclude(JsonInclude.Include.NON_NULL)
        private String registrationObjectId;
    }
}
