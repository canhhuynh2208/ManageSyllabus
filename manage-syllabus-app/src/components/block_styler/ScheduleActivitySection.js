import React, { useEffect, useState, useMemo } from "react";
import { Divider, Button, Input, Tag, Tooltip, message } from "antd";
import {
  PlusOutlined,
  DeleteOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
  AppstoreAddOutlined,
} from "@ant-design/icons";
import TeachingActivityService from "../../services/teachingActivityService";
import { DEFAULT_SCHEDULE_ACTIVITIES } from "./constants";

const ActivityRowItem = ({
  item,
  index,
  total,
  onMoveUp,
  onMoveDown,
  onRemove,
}) => {
  const canDelete = total > 1;

  return (
    <div className="p-2 bg-indigo-50/50 border border-indigo-200 rounded-md flex items-center justify-between gap-2 hover:bg-indigo-50 transition-colors">
      <div className="flex-1 min-w-0 flex items-center gap-1.5 flex-wrap">
        <span className="text-[11px] font-bold text-indigo-900 truncate">
          {index + 1}. {item.name}
        </span>
        {item.is_draft && (
          <Tag color="orange" className="mr-0 text-[10px]">
            Mới
          </Tag>
        )}
        <Tag color="geekblue" className="mr-0 text-[10px]">
          2 cột (HĐ + Giờ)
        </Tag>
      </div>
      <div className="flex items-center gap-0.5 shrink-0">
        <Tooltip title="Đưa lên trước">
          <Button
            size="small"
            type="text"
            disabled={index === 0}
            icon={<ArrowUpOutlined className="text-[11px]" />}
            onClick={() => onMoveUp(index)}
          />
        </Tooltip>
        <Tooltip title="Đưa xuống sau">
          <Button
            size="small"
            type="text"
            disabled={index === total - 1}
            icon={<ArrowDownOutlined className="text-[11px]" />}
            onClick={() => onMoveDown(index)}
          />
        </Tooltip>
        <Tooltip
          title={
            canDelete
              ? "Gỡ khỏi phiên bản đề cương mẫu này"
              : "Cần giữ tối thiểu 1 hoạt động dạy & học"
          }
        >
          <Button
            size="small"
            type="text"
            danger
            disabled={!canDelete}
            icon={<DeleteOutlined />}
            onClick={() => onRemove(index)}
          />
        </Tooltip>
      </div>
    </div>
  );
};

const QuickAddCatalogBar = ({ availableCatalog, onSelectCatalog }) => {
  if (availableCatalog.length === 0) return null;

  return (
    <div className="mb-2.5">
      <span className="text-[11px] text-gray-500 font-medium block mb-1">
        Thêm nhanh từ danh mục có sẵn:
      </span>
      <div className="flex flex-wrap gap-1.5">
        {availableCatalog.map((cat) => (
          <Button
            key={cat.id}
            size="small"
            type="dashed"
            icon={<PlusOutlined className="text-[10px]" />}
            className="text-xs text-indigo-700 border-indigo-300 hover:border-indigo-500 bg-white"
            onClick={() => onSelectCatalog(cat)}
          >
            {cat.name}
          </Button>
        ))}
      </div>
    </div>
  );
};

export const ScheduleActivitySection = ({
  tableCode,
  activityTypes = [],
  onChangeActivityTypes,
}) => {
  const [catalog, setCatalog] = useState(DEFAULT_SCHEDULE_ACTIVITIES);
  const [newName, setNewName] = useState("");

  const isScheduleBlock =
    tableCode === "teaching_schedule" || tableCode === "teaching_sessions";

  useEffect(() => {
    if (!isScheduleBlock) return;
    TeachingActivityService.getActivityTypes()
      .then((list) => {
        if (list.length > 0) setCatalog(list);
      })
      .catch(() => {});
  }, [isScheduleBlock]);

  const availableCatalog = useMemo(() => {
    const activeNames = new Set(
      (activityTypes || []).map((a) => String(a.name || "").trim().toLowerCase()),
    );
    return catalog.filter(
      (c) => !activeNames.has(String(c.name || "").trim().toLowerCase()),
    );
  }, [catalog, activityTypes]);

  if (!isScheduleBlock) return null;

  const handleAddFromCatalog = (catItem) => {
    onChangeActivityTypes([
      ...activityTypes,
      { id: catItem.id, name: catItem.name },
    ]);
  };

  const handleCreateCustomActivity = () => {
    const trimmed = newName.trim();
    if (!trimmed) return;
    const isDuplicate = activityTypes.some(
      (a) => String(a.name || "").trim().toLowerCase() === trimmed.toLowerCase(),
    );
    if (isDuplicate) {
      message.warning("Hoạt động này đã có trong danh sách của mẫu.");
      return;
    }
    const matchedCatalog = catalog.find(
      (c) => String(c.name || "").trim().toLowerCase() === trimmed.toLowerCase(),
    );
    const nextItem = matchedCatalog
      ? { id: matchedCatalog.id, name: matchedCatalog.name }
      : { id: `draft_${Date.now()}`, name: trimmed, is_draft: true };

    onChangeActivityTypes([...activityTypes, nextItem]);
    setNewName("");
  };

  const handleMove = (fromIdx, toIdx) => {
    if (toIdx < 0 || toIdx >= activityTypes.length) return;
    const next = [...activityTypes];
    const [moved] = next.splice(fromIdx, 1);
    next.splice(toIdx, 0, moved);
    onChangeActivityTypes(next);
  };

  const handleRemove = (idx) => {
    if (activityTypes.length <= 1) return;
    onChangeActivityTypes(activityTypes.filter((_, i) => i !== idx));
  };

  return (
    <div>
      <Divider className="my-3" />
      <div className="flex items-center justify-between mb-2 gap-2">
        <h4 className="text-xs font-bold uppercase text-gray-600 m-0 flex items-center gap-1.5">
          <AppstoreAddOutlined className="text-indigo-600" />
          <span>Hoạt động dạy &amp; học</span>
        </h4>
        <Tag color="purple" className="mr-0 text-[10px]">
          {activityTypes.length} hoạt động ({activityTypes.length * 2} cột)
        </Tag>
      </div>

      <div className="text-[11px] text-gray-500 mb-2.5 bg-slate-50 p-2 rounded border border-slate-100">
        Tùy chỉnh các cột hoạt động áp dụng riêng cho phiên bản đề cương mẫu này.
      </div>

      <div className="space-y-1.5 mb-3">
        {activityTypes.map((item, idx) => (
          <ActivityRowItem
            key={`${item.id ?? item.name}_${idx}`}
            item={item}
            index={idx}
            total={activityTypes.length}
            onMoveUp={(i) => handleMove(i, i - 1)}
            onMoveDown={(i) => handleMove(i, i + 1)}
            onRemove={handleRemove}
          />
        ))}
      </div>

      <QuickAddCatalogBar
        availableCatalog={availableCatalog}
        onSelectCatalog={handleAddFromCatalog}
      />

      <div className="flex items-center gap-1.5">
        <Input
          size="small"
          placeholder="Nhập tên hoạt động mới (VD: Thực hành Lab)..."
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          onPressEnter={(e) => {
            e.preventDefault();
            handleCreateCustomActivity();
          }}
        />
        <Button
          size="small"
          type="primary"
          ghost
          icon={<PlusOutlined />}
          disabled={!newName.trim()}
          onClick={handleCreateCustomActivity}
        >
          Thêm
        </Button>
      </div>
    </div>
  );
};

export default ScheduleActivitySection;
