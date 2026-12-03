import React, { useEffect, useState } from "react";
import {
  Button,
  Input,
  Tag,
  Tooltip,
  Popconfirm,
} from "antd";
import {
  ArrowLeftOutlined,
  SaveOutlined,
  SendOutlined,
  EyeOutlined,
  PlusOutlined,
  FileWordOutlined,
  FormatPainterOutlined,
  UndoOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  LoadingOutlined,
  ReloadOutlined,
} from "@ant-design/icons";

/**
 * Thẻ hiển thị trạng thái đồng bộ lưu trữ của đề cương mẫu (đang lưu, chưa lưu, lỗi, đã lưu).
 */
const SyncStatusTag = ({ status }) => {
  if (status === "syncing") {
    return (
      <Tag color="blue" icon={<LoadingOutlined spin />}>
        Đang lưu...
      </Tag>
    );
  }
  if (status === "unsaved") {
    return (
      <Tag color="orange" icon={<ClockCircleOutlined />}>
        Chưa lưu thay đổi
      </Tag>
    );
  }
  if (status === "error") {
    return (
      <Tag color="red" icon={<CloseCircleOutlined />}>
        Lỗi lưu trữ
      </Tag>
    );
  }
  return (
    <Tag color="green" icon={<CheckCircleOutlined />}>
      Đã lưu
    </Tag>
  );
};

/**
 * Thanh tiêu đề và công cụ chính của Template Studio (đổi tên mẫu, xem trước DOCX, lưu, ban hành và định dạng hàng loạt).
 */
const TemplateStudioHeader = ({
  templateName,
  version,
  publishedAt,
  isPublished: isPublishedProp,
  syncStatus,
  hasUnsavedChanges,
  actionLoading,
  canRollback,
  onBack,
  onReload,
  onSaveManual,
  onUpdateTemplateName,
  onOpenAddMainModal,
  onOpenHeaderFooterModal,
  onOpenBulkSpacingModal,
  onRollbackBulkSpacing,
  onOpenDocxPreview,
  onPublish,
}) => {
  const [localName, setLocalName] = useState(templateName || "");

  useEffect(() => {
    setLocalName(templateName || "");
  }, [templateName]);

  const canSave = Boolean(
    hasUnsavedChanges ?? (syncStatus === "unsaved" || syncStatus === "error"),
  );
  const isPublished = Boolean(isPublishedProp || publishedAt);

  const getSaveTooltipTitle = () => {
    if (!isPublished) {
      return canSave
        ? "Lưu bản nháp đề cương mẫu (chưa ban hành)"
        : "Không có thay đổi cần lưu";
    }
    return canSave
      ? "Lưu và gửi thông báo cập nhật đến các đề cương"
      : "Không có thay đổi cấu trúc hoặc định dạng cần thông báo";
  };

  const handleBlur = () => {
    if (localName.trim() === templateName) return;
    onUpdateTemplateName(localName.trim());
  };

  const handleKeyDown = (e) => {
    if (e.key !== "Enter") return;
    e.target.blur();
  };

  return (
    <div className="bg-white p-4 rounded-xl shadow-xs mb-6 border border-gray-200 space-y-3">
      {/* Hàng 1: Tiêu đề Template, Metadata & Nhóm nút Hành động (Lưu, Ban hành, Xem trước) */}
      <div className="flex flex-wrap lg:flex-nowrap justify-between items-center gap-3">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <Button
            type="text"
            icon={<ArrowLeftOutlined />}
            onClick={onBack}
            title="Quay lại danh sách"
            className="shrink-0"
          />
          <div className="flex items-center gap-2 flex-wrap min-w-0">
            <span className="text-gray-500 font-medium text-sm whitespace-nowrap">
              Studio Template:
            </span>
            <Input
              value={localName}
              onChange={(e) => setLocalName(e.target.value)}
              onBlur={handleBlur}
              onKeyDown={handleKeyDown}
              style={{
                width: `${Math.min(Math.max((localName || "").length + 3, 14), 30)}ch`,
              }}
              className="font-bold text-gray-800 text-lg border-none shadow-none bg-transparent hover:bg-gray-100 focus:bg-white px-2 py-0 rounded"
              placeholder="Tên đề cương mẫu..."
            />
            {version && (
              <Tag color="blue" className="m-0">
                {String(version).toLowerCase().startsWith("v")
                  ? version
                  : `v${version}`}
              </Tag>
            )}
            {isPublished ? (
              <Tooltip
                title={
                  publishedAt
                    ? `Ban hành lúc ${new Date(publishedAt).toLocaleString("vi-VN")}`
                    : "Đề cương mẫu đã được ban hành"
                }
              >
                <Tag color="success" icon={<CheckCircleOutlined />} className="m-0">
                  Đã ban hành
                </Tag>
              </Tooltip>
            ) : (
              <Tag color="warning" icon={<ClockCircleOutlined />} className="m-0">
                Bản nháp
              </Tag>
            )}
            <SyncStatusTag status={syncStatus} />
          </div>
        </div>

        {/* Nhóm nút chính: Xem trước DOCX, Lưu và Ban hành */}
        <div className="flex items-center gap-2 shrink-0 flex-wrap">
          <Button
            type="primary"
            icon={<EyeOutlined />}
            onClick={onOpenDocxPreview}
            loading={actionLoading}
            className="bg-indigo-600 hover:bg-indigo-700"
          >
            Xem trước DOCX
          </Button>

          <Tooltip title={getSaveTooltipTitle()}>
            <Button
              type={canSave ? "primary" : "default"}
              icon={<SaveOutlined />}
              onClick={onSaveManual}
              loading={actionLoading}
              disabled={!canSave || actionLoading}
              className={canSave ? "bg-amber-600 hover:bg-amber-700 text-white" : ""}
            >
              Lưu thay đổi
            </Button>
          </Tooltip>

          {!isPublished && (
            <Popconfirm
              title="Xác nhận Ban hành Đề cương mẫu?"
              description="Tất cả Giảng viên đang mở đề cương của Template này sẽ nhận thông báo cập nhật qua SSE."
              okText="Đồng ý ban hành"
              cancelText="Hủy"
              onConfirm={onPublish}
            >
              <Tooltip title="Ban hành đề cương mẫu cho toàn bộ hệ thống">
                <Button
                  type="primary"
                  className="bg-green-600 hover:bg-green-700"
                  icon={<SendOutlined />}
                  loading={actionLoading}
                >
                  Ban hành
                </Button>
              </Tooltip>
            </Popconfirm>
          )}
        </div>
      </div>

      {/* Hàng 2: Thanh công cụ thiết kế cố định bố cục (Trái: Cấu trúc mẫu | Phải: Định dạng hàng loạt) */}
      <div className="pt-2.5 border-t border-gray-100 flex flex-wrap justify-between items-center gap-2">
        <div className="flex items-center gap-2 flex-wrap">
          <Tooltip title="Tải lại dữ liệu">
            <Button icon={<ReloadOutlined />} onClick={onReload} disabled={actionLoading} />
          </Tooltip>

          <Button
            type="dashed"
            icon={<PlusOutlined />}
            onClick={onOpenAddMainModal}
            className="border-indigo-400 text-indigo-600 hover:bg-indigo-50"
          >
            Thêm Phần lớn
          </Button>

          <Button
            icon={<FileWordOutlined />}
            onClick={onOpenHeaderFooterModal}
          >
            Header &amp; Footer
          </Button>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <Button
            icon={<FormatPainterOutlined />}
            onClick={onOpenBulkSpacingModal}
          >
            Định dạng hàng loạt
          </Button>

          <Tooltip
            title={
              canRollback
                ? "Hoàn tác thao tác định dạng hàng loạt gần nhất"
                : "Chưa có thao tác định dạng hàng loạt để hoàn tác"
            }
          >
            <Button
              danger={canRollback}
              icon={<UndoOutlined />}
              onClick={onRollbackBulkSpacing}
              disabled={!canRollback || actionLoading}
            >
              Hoàn tác định dạng
            </Button>
          </Tooltip>
        </div>
      </div>
    </div>
  );
};

export default TemplateStudioHeader;
