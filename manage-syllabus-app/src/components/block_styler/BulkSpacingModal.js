import React, { useState, useEffect, useMemo } from "react";
import {
  Modal,
  Form,
  Radio,
  Select,
  Divider,
  Collapse,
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
} from "@ant-design/icons";
import BlockService from "../../services/blockService";
import StyleControls from "./StyleControls";

const BLOCK_TYPE_OPTIONS = [
  { value: "text", label: "Text" },
  { value: "selection", label: "Selection" },
  { value: "reference", label: "Reference" },
  { value: "table", label: "Table" },
];

const updateStyleKey = (prev, key, val) => {
  const next = { ...prev };
  if (val === undefined || val === null || val === "") {
    delete next[key];
    return next;
  }
  next[key] = val;
  return next;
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
  }, [open]);

  useEffect(() => {
    setPreviewData(null);
  }, [actionMode, scope, scopeValue, applyTitle, applyContent, titleStyle, contentStyle, overwrite]);

  const blockOptions = useMemo(
    () =>
      (blocks || []).map((b) => ({
        value: b.id,
        label: `${b.name || b.code} (${b.block_type || "text"})`,
      })),
    [blocks],
  );

  const mainSectionOptions = useMemo(
    () =>
      (mainSections || []).map((ms) => ({
        value: ms.id,
        label: `${ms.position}. ${ms.name || ms.code}`,
      })),
    [mainSections],
  );

  const handleScopeChange = (e) => {
    const nextScope = e.target.value;
    setScope(nextScope);
    setScopeValue(nextScope === "selected" ? [] : null);
    setPreviewData(null);
  };

  const validateBeforeSubmit = () => {
    if (!templateId) return false;
    if (scope === "selected" && (!Array.isArray(scopeValue) || scopeValue.length === 0)) {
      message.warning("Vui lòng chọn ít nhất một tiểu mục.");
      return false;
    }
    if (scope !== "all" && scope !== "selected" && !scopeValue) {
      message.warning("Vui lòng chọn giá trị cho phạm vi.");
      return false;
    }
    if (actionMode === "reset") {
      if (!applyTitle && !applyContent) {
        message.warning("Vui lòng chọn ít nhất Tiêu đề hoặc Nội dung để khôi phục mặc định.");
        return false;
      }
      return true;
    }
    const effectiveTitle = applyTitle ? titleStyle : {};
    const effectiveContent = applyContent ? contentStyle : {};
    if (Object.keys(effectiveTitle).length === 0 && Object.keys(effectiveContent).length === 0) {
      message.warning("Vui lòng chỉnh ít nhất một thuộc tính định dạng trước khi thực hiện.");
      return false;
    }
    return true;
  };

  const buildPayload = (dryRun) => {
    if (actionMode === "reset") {
      return {
        scope,
        scope_value: scopeValue,
        reset_default: true,
        reset_title: applyTitle,
        reset_content: applyContent,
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
    if (!validateBeforeSubmit()) return;
    try {
      setPreviewLoading(true);
      const res = await BlockService.bulkSpacing(templateId, buildPayload(true));
      setPreviewData(res);
      if (res?.updated_count === 0) {
        message.info("Không có tiểu mục nào khớp với phạm vi đã chọn.");
      }
    } catch (err) {
      message.error(err?.response?.data?.error || "Không thể xem trước.");
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleApply = async () => {
    if (!validateBeforeSubmit()) return;
    try {
      setApplyLoading(true);
      const res = await BlockService.bulkSpacing(templateId, buildPayload(false));
      const msg =
        actionMode === "reset"
          ? `Đã đưa ${res?.updated_count ?? 0} tiểu mục về định dạng mặc định.`
          : `Đã áp dụng định dạng hàng loạt cho ${res?.updated_count ?? 0} tiểu mục.`;
      message.success(msg);
      if (onApplied) onApplied(res);
      onClose();
    } catch (err) {
      message.error(err?.response?.data?.error || "Áp dụng định dạng thất bại.");
    } finally {
      setApplyLoading(false);
    }
  };

  const styleCollapseItems = [
    {
      key: "title",
      label: (
        <div className="flex items-center justify-between w-full pr-2">
          <span
            className="font-semibold text-gray-800 flex items-center gap-1.5"
            onClick={(e) => e.stopPropagation()}
          >
            <Checkbox
              checked={applyTitle}
              onChange={(e) => setApplyTitle(e.target.checked)}
            />
            <PushpinOutlined className="text-blue-600" /> TIÊU ĐỀ (Title)
            {Object.keys(titleStyle).length > 0 && (
              <Tag color="blue" className="ml-1 text-[10px]">
                {Object.keys(titleStyle).length} thuộc tính
              </Tag>
            )}
          </span>
          {Object.keys(titleStyle).length > 0 && (
            <Button
              type="link"
              size="small"
              icon={<UndoOutlined />}
              onClick={(e) => {
                e.stopPropagation();
                setTitleStyle({});
              }}
            >
              Đặt lại
            </Button>
          )}
        </div>
      ),
      children: (
        <div className={applyTitle ? "" : "opacity-50 pointer-events-none"}>
          <StyleControls
            style={titleStyle}
            defaultStyle={{}}
            onUpdate={(key, val) => setTitleStyle((prev) => updateStyleKey(prev, key, val))}
            showSpacing
            neutralEmpty
          />
        </div>
      ),
    },
    {
      key: "content",
      label: (
        <div className="flex items-center justify-between w-full pr-2">
          <span
            className="font-semibold text-gray-800 flex items-center gap-1.5"
            onClick={(e) => e.stopPropagation()}
          >
            <Checkbox
              checked={applyContent}
              onChange={(e) => setApplyContent(e.target.checked)}
            />
            <FileTextOutlined className="text-blue-600" /> NỘI DUNG (Content)
            {Object.keys(contentStyle).length > 0 && (
              <Tag color="blue" className="ml-1 text-[10px]">
                {Object.keys(contentStyle).length} thuộc tính
              </Tag>
            )}
          </span>
          {Object.keys(contentStyle).length > 0 && (
            <Button
              type="link"
              size="small"
              icon={<UndoOutlined />}
              onClick={(e) => {
                e.stopPropagation();
                setContentStyle({});
              }}
            >
              Đặt lại
            </Button>
          )}
        </div>
      ),
      children: (
        <div className={applyContent ? "" : "opacity-50 pointer-events-none"}>
          <StyleControls
            style={contentStyle}
            defaultStyle={{}}
            onUpdate={(key, val) => setContentStyle((prev) => updateStyleKey(prev, key, val))}
            showSpacing
            neutralEmpty
          />
        </div>
      ),
    },
  ];

  return (
    <Modal
      title={
        <span className="flex items-center gap-2 text-blue-800">
          <FormatPainterOutlined /> Định dạng hàng loạt các tiểu mục
        </span>
      }
      open={open}
      onCancel={onClose}
      width={780}
      styles={{ body: { maxHeight: "75vh", overflowY: "auto" } }}
      footer={[
        <Button key="cancel" onClick={onClose}>
          Đóng
        </Button>,
        <Button
          key="preview"
          icon={<EyeOutlined />}
          onClick={handleDryRun}
          loading={previewLoading}
        >
          Xem trước phạm vi
        </Button>,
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
        <Form.Item label="Phạm vi áp dụng" className="mb-3">
          <Radio.Group value={scope} onChange={handleScopeChange}>
            <Radio value="all">Tất cả tiểu mục</Radio>
            <Radio value="main_section">Theo Phần lớn</Radio>
            <Radio value="block_type">Theo loại block</Radio>
            <Radio value="selected">Chọn tiểu mục</Radio>
          </Radio.Group>
        </Form.Item>

        {scope === "main_section" && (
          <Form.Item label="Chọn Phần lớn" className="mb-3">
            <Select
              value={scopeValue}
              onChange={setScopeValue}
              options={mainSectionOptions}
              placeholder="Chọn phần lớn..."
            />
          </Form.Item>
        )}

        {scope === "block_type" && (
          <Form.Item label="Chọn loại block" className="mb-3">
            <Select
              value={scopeValue}
              onChange={setScopeValue}
              options={BLOCK_TYPE_OPTIONS}
              placeholder="Chọn loại block..."
            />
          </Form.Item>
        )}

        {scope === "selected" && (
          <Form.Item label="Chọn các tiểu mục cần định dạng" className="mb-3">
            <Select
              mode="multiple"
              allowClear
              showSearch
              optionFilterProp="label"
              value={Array.isArray(scopeValue) ? scopeValue : []}
              onChange={setScopeValue}
              options={blockOptions}
              placeholder="Chọn một hoặc nhiều tiểu mục..."
            />
          </Form.Item>
        )}

        <Form.Item label="Chế độ định dạng" className="mb-3">
          <Radio.Group value={actionMode} onChange={(e) => setActionMode(e.target.value)}>
            <Radio value="custom">Tự cấu hình định dạng</Radio>
            <Radio value="reset">Khôi phục về mặc định hết</Radio>
          </Radio.Group>
        </Form.Item>

        {actionMode === "reset" ? (
          <div className="space-y-3">
            <Alert
              type="info"
              showIcon
              message="Xóa các định dạng riêng của tiểu mục để trở về mặc định chung của Template (có thể Hoàn tác 1 bước)."
            />
            <div className="flex items-center gap-6">
              <Checkbox checked={applyTitle} onChange={(e) => setApplyTitle(e.target.checked)}>
                Khôi phục TIÊU ĐỀ (Title) về mặc định
              </Checkbox>
              <Checkbox checked={applyContent} onChange={(e) => setApplyContent(e.target.checked)}>
                Khôi phục NỘI DUNG (Content) về mặc định
              </Checkbox>
            </div>
          </div>
        ) : (
          <>
            <Divider className="my-3">Cấu hình định dạng (trống mặc định, tự cấu hình thuộc tính cần đổi)</Divider>
            <Collapse defaultActiveKey={["title", "content"]} items={styleCollapseItems} />
            <Form.Item className="mt-3 mb-0">
              <Checkbox
                checked={overwrite}
                onChange={(e) => setOverwrite(e.target.checked)}
              >
                Ghi đè cấu hình hiện tại (bỏ chọn để chỉ áp dụng cho thuộc tính chưa cấu hình)
              </Checkbox>
            </Form.Item>
          </>
        )}
      </Form>

      {previewData && (
        <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded max-h-56 overflow-y-auto">
          <div className="font-semibold text-sm mb-2 text-blue-900">
            Sẽ áp dụng cho {previewData.updated_count} tiểu mục:
          </div>
          <ul className="text-xs space-y-1">
            {(previewData.affected_blocks || []).map((b) => (
              <li key={b.id} className="text-gray-700">
                <span className="font-mono text-gray-500">[{b.code}]</span>{" "}
                <span className="font-medium">{b.name}</span>{" "}
                <span className="text-gray-400">({b.block_type})</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Modal>
  );
};

export default BulkSpacingModal;
