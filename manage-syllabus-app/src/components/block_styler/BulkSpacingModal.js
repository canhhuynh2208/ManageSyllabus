import React, { useState, useEffect, useMemo } from "react";
import {
  Modal,
  Form,
  Radio,
  Select,
  Checkbox,
  Button,
  Tag,
  Alert,
  message,
} from "antd";
import {
  EyeOutlined,
  CheckOutlined,
  FormatPainterOutlined,
  PushpinOutlined,
  FileTextOutlined,
  UndoOutlined,
  ColumnHeightOutlined,
} from "@ant-design/icons";
import BlockService from "../../services/blockService";
import StyleControls, { SpacingControls } from "./StyleControls";

const BLOCK_TYPE_OPTIONS = [
  { value: "text", label: "Text" },
  { value: "selection", label: "Selection" },
  { value: "reference", label: "Reference" },
  { value: "table", label: "Table" },
];

const SPACING_PRESETS = [
  { label: "Chuẩn NĐ 30/2020 (1.15 · 2/2pt)", value: { line_spacing: 1.15, space_before_pt: 2, space_after_pt: 2 } },
  { label: "Khít / Bảng (1.0 · 0/0pt)", value: { line_spacing: 1.0, space_before_pt: 0, space_after_pt: 0 } },
  { label: "Thoáng (1.5 · 4/4pt)", value: { line_spacing: 1.5, space_before_pt: 4, space_after_pt: 4 } },
];

/**
 * Cập nhật hoặc xóa thuộc tính style theo khóa khi giá trị rỗng.
 */
const updateStyleKey = (prev, key, val) => {
  const next = { ...prev };
  if (val === undefined || val === null || val === "") {
    delete next[key];
    return next;
  }
  next[key] = val;
  return next;
};

// [Kỹ thuật: Pure Validation + Guard Clauses (Early Return)]
// Tách hàm kiểm tra hợp lệ thành pure function độc lập và thoát sớm ngay khi
// gặp điều kiện sai, giúp loại bỏ hoàn toàn if-else lồng nhau (nested if).
const validateBulkInputs = ({
  templateId,
  scope,
  scopeValue,
  actionMode,
  applyTitle,
  applyContent,
  titleStyle,
  contentStyle,
  spacingStyle,
}) => {
  if (!templateId) return false;
  if (scope === "selected" && (!Array.isArray(scopeValue) || scopeValue.length === 0)) {
    message.warning("Vui lòng chọn ít nhất một tiểu mục.");
    return false;
  }
  if (scope !== "all" && scope !== "selected" && !scopeValue) {
    message.warning("Vui lòng chọn giá trị cho phạm vi.");
    return false;
  }
  if (actionMode === "reset" || actionMode === "spacing") {
    if (!applyTitle && !applyContent) {
      message.warning("Vui lòng chọn ít nhất Tiêu đề hoặc Nội dung.");
      return false;
    }
    if (actionMode === "spacing" && Object.keys(spacingStyle).length === 0) {
      message.warning("Vui lòng nhập ít nhất một thông số khoảng cách.");
      return false;
    }
    return true;
  }
  const hasTitle = applyTitle && Object.keys(titleStyle).length > 0;
  const hasContent = applyContent && Object.keys(contentStyle).length > 0;
  if (!hasTitle && !hasContent) {
    message.warning("Vui lòng chỉnh ít nhất một thuộc tính định dạng trước khi thực hiện.");
    return false;
  }
  return true;
};

// [Kỹ thuật: Component Composition & Single Responsibility Principle (SRP)]
// Tách modal lớn thành các sub-component trình bày độc lập (ScopeSelector,
// StyleColumnCard, QuickSpacingSection) chỉ nhận props và callback, giúp mỗi
// phần dễ đọc, dễ tái sử dụng và dễ viết unit test riêng lẻ.
const ScopeSelector = ({ scope, scopeValue, onScopeChange, onValueChange, mainSectionOptions, blockOptions }) => (
  <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 mb-3">
    <div className="text-xs font-semibold text-gray-700 mb-2">1. Phạm vi áp dụng</div>
    <Radio.Group value={scope} onChange={onScopeChange} className="flex flex-wrap gap-y-1">
      <Radio value="all">Tất cả tiểu mục</Radio>
      <Radio value="main_section">Theo Phần lớn</Radio>
      <Radio value="block_type">Theo loại block</Radio>
      <Radio value="selected">Chọn tiểu mục</Radio>
    </Radio.Group>
    {scope === "main_section" && (
      <Select className="w-full mt-2" value={scopeValue} onChange={onValueChange} options={mainSectionOptions} placeholder="Chọn phần lớn..." />
    )}
    {scope === "block_type" && (
      <Select className="w-full mt-2" value={scopeValue} onChange={onValueChange} options={BLOCK_TYPE_OPTIONS} placeholder="Chọn loại block..." />
    )}
    {scope === "selected" && (
      <Select
        mode="multiple"
        allowClear
        showSearch
        optionFilterProp="label"
        className="w-full mt-2"
        value={Array.isArray(scopeValue) ? scopeValue : []}
        onChange={onValueChange}
        options={blockOptions}
        placeholder="Chọn một hoặc nhiều tiểu mục..."
      />
    )}
  </div>
);

const StyleColumnCard = ({ title, icon, checked, onCheck, style, onChange, onReset }) => {
  const count = Object.keys(style).length;
  return (
    <div className="border border-gray-200 rounded-lg bg-white overflow-hidden flex flex-col">
      <div className="flex items-center justify-between px-3 py-2 bg-gray-50 border-b border-gray-200">
        <span className="font-semibold text-xs text-gray-800 flex items-center gap-1.5">
          <Checkbox checked={checked} onChange={(e) => onCheck(e.target.checked)} />
          {icon}
          <span>{title}</span>
          {count > 0 && <Tag color="blue" className="m-0 text-[10px]">{count} thuộc tính</Tag>}
        </span>
        {count > 0 && (
          <Button type="link" size="small" className="px-1 h-auto text-xs" icon={<UndoOutlined />} onClick={onReset}>
            Đặt lại
          </Button>
        )}
      </div>
      <div className={`p-3 ${checked ? "" : "opacity-50 pointer-events-none"}`}>
        <StyleControls style={style} defaultStyle={{}} onUpdate={onChange} showSpacing neutralEmpty />
      </div>
    </div>
  );
};

const QuickSpacingSection = ({
  spacingStyle,
  onChangeSpacing,
  onApplyPreset,
  onResetSpacing,
  applyTitle,
  setApplyTitle,
  applyContent,
  setApplyContent,
  overwrite,
  setOverwrite,
}) => (
  <div className="border border-blue-200 bg-blue-50/30 rounded-lg p-3.5 space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <span className="text-xs font-semibold text-blue-900 flex items-center gap-1.5">
        <ColumnHeightOutlined /> Cấu hình khoảng cách hàng loạt (Spacing)
      </span>
      {Object.keys(spacingStyle).length > 0 && (
        <Button type="link" size="small" className="px-1 h-auto text-xs" icon={<UndoOutlined />} onClick={onResetSpacing}>
          Xóa giá trị
        </Button>
      )}
    </div>
    <div className="flex flex-wrap items-center gap-1.5">
      <span className="text-[11px] text-gray-500 mr-1">Mẫu nhanh:</span>
      {SPACING_PRESETS.map((preset) => (
        <Button key={preset.label} size="small" className="text-[11px]" onClick={() => onApplyPreset(preset.value)}>
          {preset.label}
        </Button>
      ))}
    </div>
    <SpacingControls style={spacingStyle} defaultStyle={{}} onUpdate={onChangeSpacing} neutralEmpty />
    <div className="flex flex-wrap items-center gap-5 pt-2 border-t border-blue-100">
      <Checkbox checked={applyTitle} onChange={(e) => setApplyTitle(e.target.checked)}>Áp dụng cho TIÊU ĐỀ (Title)</Checkbox>
      <Checkbox checked={applyContent} onChange={(e) => setApplyContent(e.target.checked)}>Áp dụng cho NỘI DUNG (Content)</Checkbox>
      <Checkbox checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)}>Ghi đè cấu hình hiện tại</Checkbox>
    </div>
  </div>
);

const PreviewAffectedBox = ({ previewData }) => {
  if (!previewData) return null;
  return (
    <div className="mt-3 p-3 bg-blue-50 border border-blue-200 rounded max-h-48 overflow-y-auto">
      <div className="font-semibold text-sm mb-2 text-blue-900">
        Sẽ áp dụng cho {previewData.updated_count} tiểu mục:
      </div>
      <ul className="text-xs space-y-1 m-0 pl-4">
        {(previewData.affected_blocks || []).map((b) => (
          <li key={b.id} className="text-gray-700">
            <span className="font-mono text-gray-500">[{b.code}]</span>{" "}
            <span className="font-medium">{b.name}</span>{" "}
            <span className="text-gray-400">({b.block_type})</span>
          </li>
        ))}
      </ul>
    </div>
  );
};

export const BulkSpacingModal = ({
  open,
  templateId,
  mainSections = [],
  blocks = [],
  onApplied,
  onClose,
}) => {
  const [actionMode, setActionMode] = useState("custom");
  const [scope, setScope] = useState("all");
  const [scopeValue, setScopeValue] = useState(null);
  const [applyTitle, setApplyTitle] = useState(true);
  const [applyContent, setApplyContent] = useState(true);
  const [titleStyle, setTitleStyle] = useState({});
  const [contentStyle, setContentStyle] = useState({});
  const [spacingStyle, setSpacingStyle] = useState({});
  const [overwrite, setOverwrite] = useState(true);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [applyLoading, setApplyLoading] = useState(false);
  const [previewData, setPreviewData] = useState(null);

  useEffect(() => {
    if (open) return;
    setPreviewData(null);
    setActionMode("custom");
    setScope("all");
    setScopeValue(null);
    setApplyTitle(true);
    setApplyContent(true);
    setTitleStyle({});
    setContentStyle({});
    setSpacingStyle({});
  }, [open]);

  useEffect(() => {
    setPreviewData(null);
  }, [actionMode, scope, scopeValue, applyTitle, applyContent, titleStyle, contentStyle, spacingStyle, overwrite]);

  const blockOptions = useMemo(
    () => (blocks || []).map((b) => ({ value: b.id, label: `${b.name || b.code} (${b.block_type || "text"})` })),
    [blocks],
  );
  const mainSectionOptions = useMemo(
    () => (mainSections || []).map((ms) => ({ value: ms.id, label: `${ms.position}. ${ms.name || ms.code}` })),
    [mainSections],
  );

  const handleScopeChange = (e) => {
    const nextScope = e.target.value;
    setScope(nextScope);
    setScopeValue(nextScope === "selected" ? [] : null);
    setPreviewData(null);
  };

  const buildPayload = (dryRun) => {
    if (actionMode === "reset") {
      return { scope, scope_value: scopeValue, reset_default: true, reset_title: applyTitle, reset_content: applyContent, dry_run: dryRun };
    }
    if (actionMode === "spacing") {
      if (applyTitle && applyContent) {
        return { scope, scope_value: scopeValue, spacing: spacingStyle, overwrite, dry_run: dryRun };
      }
      return {
        scope,
        scope_value: scopeValue,
        title_style: applyTitle ? spacingStyle : {},
        content_style: applyContent ? spacingStyle : {},
        overwrite,
        dry_run: dryRun,
      };
    }
    return {
      scope,
      scope_value: scopeValue,
      title_style: applyTitle ? titleStyle : {},
      content_style: applyContent ? contentStyle : {},
      overwrite,
      dry_run: dryRun,
    };
  };

  const handleDryRun = async () => {
    if (!validateBulkInputs({ templateId, scope, scopeValue, actionMode, applyTitle, applyContent, titleStyle, contentStyle, spacingStyle })) return;
    try {
      setPreviewLoading(true);
      const res = await BlockService.bulkSpacing(templateId, buildPayload(true));
      setPreviewData(res);
      if (res?.updated_count === 0) message.info("Không có tiểu mục nào khớp với phạm vi đã chọn.");
    } catch (err) {
      message.error(err?.response?.data?.error || "Không thể xem trước.");
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleApply = async () => {
    if (!validateBulkInputs({ templateId, scope, scopeValue, actionMode, applyTitle, applyContent, titleStyle, contentStyle, spacingStyle })) return;
    try {
      setApplyLoading(true);
      const res = await BlockService.bulkSpacing(templateId, buildPayload(false));
      const successMap = {
        reset: `Đã đưa ${res?.updated_count ?? 0} tiểu mục về định dạng mặc định.`,
        spacing: `Đã cập nhật khoảng cách cho ${res?.updated_count ?? 0} tiểu mục.`,
        custom: `Đã áp dụng định dạng hàng loạt cho ${res?.updated_count ?? 0} tiểu mục.`,
      };
      message.success(successMap[actionMode]);
      if (onApplied) onApplied(res);
      onClose();
    } catch (err) {
      message.error(err?.response?.data?.error || "Áp dụng định dạng thất bại.");
    } finally {
      setApplyLoading(false);
    }
  };

  return (
    <Modal
      title={
        <span className="flex items-center gap-2 text-blue-800">
          <FormatPainterOutlined /> Định dạng &amp; Khoảng cách hàng loạt
        </span>
      }
      open={open}
      onCancel={onClose}
      width={920}
      styles={{ body: { maxHeight: "76vh", overflowY: "auto" } }}
      footer={[
        <Button key="cancel" onClick={onClose}>Đóng</Button>,
        <Button key="preview" icon={<EyeOutlined />} onClick={handleDryRun} loading={previewLoading}>Xem trước phạm vi</Button>,
        <Button
          key="apply"
          type="primary"
          danger={actionMode === "reset"}
          icon={actionMode === "reset" ? <UndoOutlined /> : <CheckOutlined />}
          onClick={handleApply}
          loading={applyLoading}
        >
          {actionMode === "reset" ? "Khôi phục mặc định" : "Áp dụng hàng loạt"}
        </Button>,
      ]}
    >
      <Form layout="vertical">
        <ScopeSelector
          scope={scope}
          scopeValue={scopeValue}
          onScopeChange={handleScopeChange}
          onValueChange={setScopeValue}
          mainSectionOptions={mainSectionOptions}
          blockOptions={blockOptions}
        />

        <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 mb-3">
          <div className="text-xs font-semibold text-gray-700 mb-2">2. Chế độ áp dụng</div>
          <Radio.Group value={actionMode} onChange={(e) => setActionMode(e.target.value)} className="flex flex-wrap gap-y-1">
            <Radio value="custom">Tự cấu hình định dạng</Radio>
            <Radio value="spacing">Khoảng cách hàng loạt (Spacing)</Radio>
            <Radio value="reset">Khôi phục về mặc định hết</Radio>
          </Radio.Group>
        </div>

        {actionMode === "spacing" && (
          <QuickSpacingSection
            spacingStyle={spacingStyle}
            onChangeSpacing={(k, v) => setSpacingStyle((prev) => updateStyleKey(prev, k, v))}
            onApplyPreset={(preset) => setSpacingStyle({ ...preset })}
            onResetSpacing={() => setSpacingStyle({})}
            applyTitle={applyTitle}
            setApplyTitle={setApplyTitle}
            applyContent={applyContent}
            setApplyContent={setApplyContent}
            overwrite={overwrite}
            setOverwrite={setOverwrite}
          />
        )}

        {actionMode === "reset" && (
          <div className="space-y-3 border border-red-200 bg-red-50/30 rounded-lg p-3.5">
            <Alert type="info" showIcon title="Xóa các định dạng riêng của tiểu mục để trở về mặc định chung của Template (có thể Hoàn tác 1 bước)." />
            <div className="flex flex-wrap items-center gap-6">
              <Checkbox checked={applyTitle} onChange={(e) => setApplyTitle(e.target.checked)}>Khôi phục TIÊU ĐỀ (Title) về mặc định</Checkbox>
              <Checkbox checked={applyContent} onChange={(e) => setApplyContent(e.target.checked)}>Khôi phục NỘI DUNG (Content) về mặc định</Checkbox>
            </div>
          </div>
        )}

        {actionMode === "custom" && (
          <div className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <StyleColumnCard
                title="TIÊU ĐỀ (Title)"
                icon={<PushpinOutlined className="text-blue-600" />}
                checked={applyTitle}
                onCheck={setApplyTitle}
                style={titleStyle}
                onChange={(key, val) => setTitleStyle((prev) => updateStyleKey(prev, key, val))}
                onReset={() => setTitleStyle({})}
              />
              <StyleColumnCard
                title="NỘI DUNG (Content)"
                icon={<FileTextOutlined className="text-blue-600" />}
                checked={applyContent}
                onCheck={setApplyContent}
                style={contentStyle}
                onChange={(key, val) => setContentStyle((prev) => updateStyleKey(prev, key, val))}
                onReset={() => setContentStyle({})}
              />
            </div>
            <Checkbox checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)}>
              Ghi đè cấu hình hiện tại (bỏ chọn để chỉ áp dụng cho thuộc tính chưa cấu hình)
            </Checkbox>
          </div>
        )}
      </Form>
      <PreviewAffectedBox previewData={previewData} />
    </Modal>
  );
};

export default BulkSpacingModal;
