package com.cmbchina.application.knowledge.api.dto.maintenance;

import com.cmbchina.application.knowledge.api.dto.InterfaceKnowledgeRequest;
import java.util.List;
import java.util.Map;
import javax.validation.Valid;
import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotNull;
import javax.validation.constraints.Size;
import lombok.Getter;
import lombok.Setter;

/** 批量组件登记请求。 */
@Getter
@Setter
public class ComponentRegistrationRequest {
    @NotBlank
    @Size(max = 64)
    private String systemCode;
    @NotBlank
    @Size(max = 64)
    private String projectCode;
    @NotBlank
    @Size(max = 255)
    private String pagePath;
    private List<@NotNull @Valid Component> components;
    private List<String> componentIds;
    private Map<String, @NotNull List<@NotNull @Valid InterfaceKnowledgeRequest>> baselineInterfaces;

    /** 注册表中可持久化的组件信息。 */
    @Getter
    @Setter
    public static class Component {
        @NotBlank
        @Size(max = 128)
        private String componentId;
        @Size(max = 255)
        private String name;
        private String description;
    }
}
