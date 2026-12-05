import React, {useEffect, useMemo, useState, useRef, memo} from "react";
import {Input, InputNumber, Select, Button, Row, Col, Collapse} from "antd";
import {PlusOutlined, DeleteOutlined} from "@ant-design/icons";
import TeachingActivityService from "../../services/teachingActivityService";
import {useSyllabusStore} from "../../store/useSyllabusStore";
import {WarningAlert} from "../../components/common";
import {DEFAULT_SCHEDULE_ACTIVITIES} from "../../components/block_styler/constants";

const {TextArea} = Input;
const {Panel} = Collapse;
const EMPTY_ARRAY = [];
const EMPTY_OBJECT = {};

const COLOR_PALETTE = [
  "text-blue-600",
  "text-green-600",
  "text-purple-600",
  "text-amber-600",
];

/**
 * Xác định màu hiển thị, khóa nhãn tùy biến, nhãn rút gọn và cờ tự học
 * dựa trên tên loại hoạt động giảng dạy.
 */
const resolveActivityMeta = (typeName, idx = 0) => {
  const normalized = (typeName || "").trim().toLowerCase();
  if (normalized.includes("tự học") || normalized.includes("self")) {
    return {
      color: "text-purple-600",
      labelKey: "col_self_act",
      shortLabel: "Tự học",
      isSelfStudy: true,
    };
  }
  if (normalized.includes("trực tuyến") || normalized.includes("online")) {
    return {
      color: "text-green-600",
      labelKey: "col_online_act",
      shortLabel: "Online",
      isSelfStudy: false,
    };
  }
  if (
    normalized.includes("trực tiếp") ||
    normalized.includes("trên lớp") ||
    normalized.includes("offline") ||
    normalized.includes("ftf")
  ) {
    return {
      color: "text-blue-600",
      labelKey: "col_ftf_act",
      shortLabel: "Offline",
      isSelfStudy: false,
    };
  }
  return {
    color: COLOR_PALETTE[idx % COLOR_PALETTE.length],
    labelKey: null,
    shortLabel: (typeName || "Hoạt động").split(" ")[0],
    isSelfStudy: false,
  };
};

const normalizeName = (val) => String(val || "").trim().toLowerCase();

const getActivityName = (act) =>
  String(act?.name || act?.activity_type?.name || "").trim();

const findActivityRecord = (activities, targetName) => {
  if (!Array.isArray(activities)) return null;
  const targetNorm = normalizeName(targetName);
  return (
    activities.find((act) => normalizeName(getActivityName(act)) === targetNorm) ||
    null
  );
};

/**
 * Cập nhật trường nội dung hoặc số giờ của hoạt động theo tên,
 * hoặc thêm mới bản ghi nếu hoạt động chưa tồn tại trong buổi học.
 */
const upsertActivityList = (activities, activityName, field, val) => {
  const currentActs = Array.isArray(activities) ? [...activities] : [];
  const targetNorm = normalizeName(activityName);
  const existingIdx = currentActs.findIndex(
    (act) => normalizeName(getActivityName(act)) === targetNorm,
  );

  if (existingIdx < 0) {
    return [
      ...currentActs,
      {
        name: activityName,
        content: field === "content" ? val : "",
        hours: field === "hours" ? val : 0,
        position: currentActs.length,
      },
    ];
  }

  return currentActs.map((act, idx) =>
    idx === existingIdx
      ? {...act, name: activityName, [field]: val}
      : act,
  );
};

/**
 * Hợp nhất danh sách cột hoạt động từ cấu hình mẫu và dữ liệu buổi học hiện tại,
 * loại bỏ trùng lặp theo tên đã chuẩn hóa.
 */
const mergeSessionActivityColumns = (templateActivities, sessionActivities) => {
  const merged = [];
  const seen = new Set();
  (templateActivities || []).forEach((t) => {
    const name = String(t?.name || "").trim();
    const norm = normalizeName(name);
    if (!norm || seen.has(norm)) return;
    seen.add(norm);
    merged.push({name});
  });
  (sessionActivities || []).forEach((act) => {
    const name = getActivityName(act);
    const norm = normalizeName(name);
    if (!norm || seen.has(norm)) return;
    seen.add(norm);
    merged.push({name});
  });
  return merged;
};

/**
 * Suy ra khóa nhóm lịch trình (morning, evening hoặc practice) từ tên nhóm.
 */
const resolveScheduleGroupKey = (groupName = "") => {
  const norm = String(groupName || "").trim().toLowerCase();
  if (norm.includes("thực hành") || norm.includes("practice")) return "practice";
  if (norm.includes("chiều") || norm.includes("tối") || norm.includes("evening")) {
    return "evening";
  }
  return "morning";
};

/**
 * Tính tổng số giờ theo từng loại hoạt động và tổng giờ giảng dạy
 * (loại trừ hoạt động tự học) trên toàn bộ lịch trình.
 */
const computeScheduleHours = (referenceData) => {
  const hoursMap = {};
  let teachingHours = 0;

  (referenceData || []).forEach((group) => {
    (group?.teaching_sessions || []).forEach((session) => {
      if (!Array.isArray(session?.session_activities)) return;
      session.session_activities.forEach((act) => {
        const actName = getActivityName(act);
        const key = normalizeName(actName);
        if (!key) return;
        const hours = Number(act?.hours || 0);
        hoursMap[key] = (hoursMap[key] || 0) + hours;
        if (!resolveActivityMeta(actName).isSelfStudy) {
          teachingHours += hours;
        }
      });
    });
  });

  return {hoursByName: hoursMap, totalTeachingHours: teachingHours};
};

/**
 * Hiển thị hàng ô nhập mô tả và số giờ cho từng loại hoạt động của một buổi học.
 */
const ActivityInputsRow = ({
  session,
  activityTypes,
  scheduleLabels,
  readOnly,
  onActivityChange,
}) => {
  const columns = mergeSessionActivityColumns(
    activityTypes,
    session.session_activities,
  );
  const colSpan = Math.max(8, Math.floor(24 / Math.max(1, columns.length)));

  return (
    <Row gutter={[16, 16]} className="mt-4">
      {columns.map((item, idx) => {
        const meta = resolveActivityMeta(item.name, idx);
        const found = findActivityRecord(session.session_activities, item.name);
        const currentContent = found?.content ?? "";
        const currentHours = Number(found?.hours ?? 0);
        const customTitle =
          (meta.labelKey && scheduleLabels[meta.labelKey]) || item.name;

        return (
          <Col span={colSpan} key={`${item.name}_${idx}`}>
            <div className="bg-white border border-gray-200 p-3 rounded-lg shadow-sm">
              <div
                className={`text-[10px] font-bold uppercase tracking-wider mb-2 ${meta.color}`}
              >
                {customTitle}
              </div>
              <TextArea
                autoSize={{minRows: 2, maxRows: 4}}
                placeholder="Mô tả hoạt động..."
                className="rounded-md text-sm bg-gray-50/50 mb-3"
                value={currentContent}
                disabled={readOnly}
                onChange={(e) =>
                  onActivityChange(item.name, "content", e.target.value)
                }
              />
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-bold text-gray-500 uppercase whitespace-nowrap">
                  Số giờ:
                </span>
                <InputNumber
                  min={0}
                  step={0.5}
                  className="w-full rounded-md"
                  placeholder="0"
                  value={currentHours}
                  disabled={readOnly}
                  onChange={(val) =>
                    onActivityChange(item.name, "hours", Number(val || 0))
                  }
                />
              </div>
            </div>
          </Col>
        );
      })}
    </Row>
  );
};

/**
 * Biểu mẫu chỉnh sửa chi tiết một buổi học gồm số buổi, nội dung,
 * các hoạt động, liên kết CLO/đánh giá/tài liệu và cột tùy biến.
 */
const SessionContent = ({
  session,
  groupKey = "morning",
  cloOptions,
  assessmentOptions,
  materialOptions,
  activityTypes = DEFAULT_SCHEDULE_ACTIVITIES,
  readOnly = false,
  onChange,
}) => {
  const labelOverrides =
    useSyllabusStore((state) => state.labelOverrides) || EMPTY_OBJECT;
  const scheduleLabels =
    labelOverrides.teaching_sessions || labelOverrides.teaching_schedule || EMPTY_OBJECT;
  const customColumns =
    useSyllabusStore((state) => state.customColumns) || EMPTY_ARRAY;
  const customValues =
    useSyllabusStore((state) => state.customValues) || EMPTY_OBJECT;
  const updateCustomValue = useSyllabusStore(
    (state) => state.updateCustomValue,
  );

  const scheduleCustomCols = customColumns.filter(
    (c) =>
      (c.table_code === "teaching_sessions" || c.table_code === "teaching_schedule") &&
      c.is_active !== false,
  );
  const effectiveActivityTypes =
    activityTypes.length > 0 ? activityTypes : DEFAULT_SCHEDULE_ACTIVITIES;

  const handleActivityChange = (activityName, field, val) => {
    const nextActs = upsertActivityList(
      session.session_activities,
      activityName,
      field,
      val,
    );
    onChange({...session, session_activities: nextActs});
  };

  const handleFieldChange = (field, val) => {
    onChange({...session, [field]: val});
  };

  const handleRelationChange = (field, selectedIds) => {
    onChange({
      ...session,
      [field]: (selectedIds || []).map((id) => ({id})),
    });
  };

  const selectedCloIds = useMemo(
    () =>
      (session.course_learning_outcomes || []).map((v) =>
        typeof v === "object" ? v.id : v,
      ),
    [session.course_learning_outcomes],
  );
  const selectedAssessmentIds = useMemo(
    () =>
      (session.assessments || []).map((v) =>
        typeof v === "object" ? v.id : v,
      ),
    [session.assessments],
  );
  const selectedMaterialIds = useMemo(
    () =>
      (session.learning_materials || []).map((v) =>
        typeof v === "object" ? v.id : v,
      ),
    [session.learning_materials],
  );

  return (
    <>
      <Row gutter={16}>
        <Col span={3}>
          <div className="text-[11px] font-bold text-gray-500 uppercase tracking-wider mb-1">
            {scheduleLabels.col_session || "Buổi số"}
          </div>
          <InputNumber
            min={1}
            className="w-full rounded-md"
            placeholder="VD: 1"
            value={session.session_no}
            disabled={readOnly}
            onChange={(val) =>
              handleFieldChange("session_no", Number(val || 1))
            }
          />
        </Col>
        <Col span={21}>
          <div className="text-[11px] font-bold text-gray-500 uppercase tracking-wider mb-1">
            {scheduleLabels.col_content || "Nội dung giảng dạy"}
          </div>
          <TextArea
            autoSize={{minRows: 3, maxRows: 15}}
            placeholder="Nhập nội dung bài giảng..."
            className="rounded-md text-sm"
            value={session.content ?? ""}
            disabled={readOnly}
            onChange={(e) => handleFieldChange("content", e.target.value)}
          />
        </Col>
      </Row>

      <ActivityInputsRow
        session={session}
        activityTypes={effectiveActivityTypes}
        scheduleLabels={scheduleLabels}
        readOnly={readOnly}
        onActivityChange={handleActivityChange}
      />

      <div className="border-t border-gray-100 mt-5 pt-4">
        <Row gutter={16}>
          <Col span={8}>
            <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1">
              {scheduleLabels.col_clo || "Đáp ứng CLOs"}
            </div>
            <Select
              mode="multiple"
              allowClear
              options={cloOptions}
              placeholder="Chọn CLO..."
              className="w-full rounded-md"
              value={selectedCloIds}
              disabled={readOnly}
              onChange={(ids) =>
                handleRelationChange("course_learning_outcomes", ids)
              }
            />
          </Col>
          <Col span={8}>
            <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1">
              {scheduleLabels.col_assessment || "Đánh giá (Assessments)"}
            </div>
            <Select
              mode="multiple"
              allowClear
              options={assessmentOptions}
              placeholder="Chọn phương pháp..."
              className="w-full rounded-md"
              value={selectedAssessmentIds}
              disabled={readOnly}
              onChange={(ids) => handleRelationChange("assessments", ids)}
            />
          </Col>
          <Col span={8}>
            <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1">
              {scheduleLabels.col_material || "Tài liệu học tập"}
            </div>
            <Select
              mode="multiple"
              allowClear
              options={materialOptions}
              placeholder="Chọn tài liệu..."
              className="w-full rounded-md"
              value={selectedMaterialIds}
              disabled={readOnly}
              onChange={(ids) =>
                handleRelationChange("learning_materials", ids)
              }
            />
          </Col>
        </Row>
      </div>

      {scheduleCustomCols.length > 0 && (
        <div className="border-t border-gray-100 mt-4 pt-3">
          <Row gutter={16}>
            {scheduleCustomCols.map((col) => {
              const sessionKey = session.session_no || session.id || 0;
              const scopedKey = `${col.id}_${groupKey}_${sessionKey}`;
              const legacyKey = `${col.id}_${sessionKey}`;
              const val =
                customValues[scopedKey] ??
                customValues[legacyKey] ??
                customValues[col.id] ??
                col.default_value ??
                "";
              return (
                <Col
                  span={Math.max(
                    6,
                    Math.floor(24 / scheduleCustomCols.length),
                  )}
                  key={col.id || col.column_key}
                >
                  <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1">
                    {col.column_label}
                  </div>
                  <Input
                    placeholder={`Nhập ${col.column_label}...`}
                    className="w-full rounded-md text-sm font-normal text-gray-700"
                    value={val}
                    disabled={readOnly}
                    onChange={(e) => updateCustomValue(scopedKey, e.target.value)}
                  />
                </Col>
              );
            })}
          </Row>
        </div>
      )}
    </>
  );
};

/**
 * Thẻ hiển thị một nhóm lịch trình giảng dạy cùng danh sách buổi học dạng thu gọn.
 */
const ScheduleGroupCard = ({
  group,
  groupIdx,
  cloOptions,
  assessmentOptions,
  materialOptions,
  activityTypes,
  readOnly = false,
  onAddSession,
  onUpdateSession,
  onRemoveSession,
}) => {
  const groupName =
    group?.schedule_group?.name || `Nhóm lịch trình ${groupIdx + 1}`;
  const groupKey = resolveScheduleGroupKey(groupName);
  const sessions = group?.teaching_sessions || [];

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
      <div className="px-5 py-3 border-b border-gray-100 bg-gray-50/80">
        <span className="text-[12px] font-bold text-gray-600 uppercase tracking-wider">
          {groupName}
        </span>
      </div>

      <div className="p-4 w-full">
        <div className="flex flex-col gap-3 w-full">
          <Collapse className="w-full bg-transparent border-none">
            {sessions.map((session, sIdx) => {
              const sessionNo = session.session_no ?? sIdx + 1;
              const panelKey = session.id
                ? String(session.id)
                : `${groupIdx}_${sIdx}`;

              return (
                <Panel
                  header={
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-blue-600">
                        Buổi học {sessionNo}
                      </span>
                      {!session.content?.trim() && (
                        <span className="text-[11px] text-amber-600 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded font-normal italic">
                          Chưa nhập nội dung
                        </span>
                      )}
                    </div>
                  }
                  key={panelKey}
                  extra={
                    !readOnly ? (
                      <DeleteOutlined
                        className="text-red-400 hover:text-red-600"
                        onClick={(e) => {
                          e.stopPropagation();
                          onRemoveSession(sIdx);
                        }}
                      />
                    ) : null
                  }
                  className="mb-3 bg-gray-50/40 border border-gray-200 rounded-lg shadow-sm"
                >
                  <SessionContent
                    session={session}
                    groupKey={groupKey}
                    cloOptions={cloOptions}
                    assessmentOptions={assessmentOptions}
                    materialOptions={materialOptions}
                    activityTypes={activityTypes}
                    readOnly={readOnly}
                    onChange={(updated) => onUpdateSession(sIdx, updated)}
                  />
                </Panel>
              );
            })}
          </Collapse>

          {!readOnly && (
            <Button
              type="dashed"
              onClick={onAddSession}
              block
              icon={<PlusOutlined />}
              className="h-10 mt-2 border-gray-300 text-gray-500 font-medium rounded-lg hover:border-blue-500 hover:text-blue-500 bg-white"
            >
              Thêm buổi học ({groupName})
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};

const getNextSessionNoInGroup = (groupSessions) => {
  let maxNo = 0;
  (groupSessions || []).forEach((s) => {
    const no = Number(s?.session_no || 0);
    if (no > maxNo) maxNo = no;
  });
  return maxNo + 1;
};

/**
 * Trình chỉnh sửa lịch trình giảng dạy theo nhóm, đồng bộ cấu trúc nhóm lịch trình
 * và cảnh báo độ lệch tổng giờ giảng dạy so với định mức tín chỉ (BR-05).
 */
const TeachingSessionEditor = ({item, readOnly = false}) => {
  const [scheduleGroupOptions, setScheduleGroupOptions] = useState([]);
  const hasInitializedRef = useRef(false);

  const storeActivityTypes = useSyllabusStore(
    (state) => state.teachingActivityTypes,
  );
  const activityTypes = useMemo(
    () =>
      Array.isArray(storeActivityTypes) && storeActivityTypes.length > 0
        ? storeActivityTypes
        : DEFAULT_SCHEDULE_ACTIVITIES,
    [storeActivityTypes],
  );

  const referenceData = useSyllabusStore(
    (state) =>
      state.localBlocks[item.code]?.data?.reference_data || EMPTY_ARRAY,
  );
  const updateLocalBlock = useSyllabusStore((state) => state.updateLocalBlock);

  const rawCloData = useSyllabusStore((state) => {
    const target = Object.values(state.localBlocks).find(
      (b) => b.data?.code === "course_learning_outcomes",
    );
    return target?.data?.reference_data || EMPTY_ARRAY;
  });

  const rawAssessmentData = useSyllabusStore((state) => {
    const target = Object.values(state.localBlocks).find(
      (b) => b.data?.code === "assessment_method",
    );
    return target?.data?.reference_data || EMPTY_ARRAY;
  });

  const rawMaterialData = useSyllabusStore((state) => {
    const target = Object.values(state.localBlocks).find(
      (b) => b.data?.code === "learning_material",
    );
    return target?.data?.reference_data || EMPTY_ARRAY;
  });

  const cloOptions = useMemo(() => {
    const list = [];
    (rawCloData || []).forEach((co, coIdx) => {
      (co.clos || []).forEach((clo, cloIdx) => {
        if (!clo.id && !clo.content) return;
        list.push({
          label: `CLO${coIdx + 1}.${cloIdx + 1} - ${clo.content || "..."}`,
          value: clo.id,
        });
      });
    });
    return list;
  }, [rawCloData]);

  const assessmentOptions = useMemo(
    () =>
      (rawAssessmentData || []).map((g) => ({
        label: g.type_assessment?.name || `Đánh giá #${g.id}`,
        value: g.id,
      })),
    [rawAssessmentData],
  );

  const materialOptions = useMemo(
    () =>
      (rawMaterialData || []).map((m) => ({
        label: m.name || `Tài liệu #${m.id}`,
        value: m.id,
      })),
    [rawMaterialData],
  );

  useEffect(() => {
    TeachingActivityService.getScheduleGroups()
      .then((list) => setScheduleGroupOptions(list))
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (scheduleGroupOptions.length === 0) return;

    const currentData =
      useSyllabusStore.getState().localBlocks[item.code]?.data
        ?.reference_data || [];

    const isFlatData =
      Array.isArray(currentData) &&
      currentData.length > 0 &&
      currentData[0].session_no !== undefined;

    const isAlreadyGrouped =
      Array.isArray(currentData) &&
      currentData.length === scheduleGroupOptions.length &&
      currentData.every(
        (g) => g?.schedule_group && Array.isArray(g?.teaching_sessions),
      );

    if (isAlreadyGrouped && hasInitializedRef.current) return;

    const syncedData = scheduleGroupOptions.map((sg) => {
      if (isFlatData) {
        const sessionsInGroup = currentData.filter(
          (session) =>
            String(session.schedule_group?.id || session.schedule_group_id) ===
            String(sg.id),
        );
        return {
          schedule_group: {id: sg.id, name: sg.name},
          teaching_sessions: sessionsInGroup,
        };
      }

      const existingGroup = Array.isArray(currentData)
        ? currentData.find(
            (entry) => String(entry?.schedule_group?.id) === String(sg.id),
          )
        : null;
      if (existingGroup) return existingGroup;

      return {
        schedule_group: {id: sg.id, name: sg.name},
        teaching_sessions: [],
      };
    });

    updateLocalBlock(item.code, {reference_data: syncedData});
    hasInitializedRef.current = true;
  }, [scheduleGroupOptions, item.code, updateLocalBlock]);

  const handleAddSession = (groupIdx) => {
    if (readOnly) return;
    const nextData = [...referenceData];
    const group = {...nextData[groupIdx]};
    const currentSessions = group.teaching_sessions || [];

    const dynamicActs = activityTypes.map((t, idx) => ({
      name: t.name,
      content: "",
      hours: 0,
      position: idx,
    }));

    const newSession = {
      session_no: getNextSessionNoInGroup(currentSessions),
      content: "",
      session_activities: dynamicActs,
      course_learning_outcomes: [],
      assessments: [],
      learning_materials: [],
    };

    group.teaching_sessions = [...currentSessions, newSession];
    nextData[groupIdx] = group;
    updateLocalBlock(item.code, {reference_data: nextData});
  };

  const handleUpdateSession = (groupIdx, sIdx, updatedSession) => {
    if (readOnly) return;
    const nextData = [...referenceData];
    const group = {...nextData[groupIdx]};
    const nextSessions = [...(group.teaching_sessions || [])];
    nextSessions[sIdx] = updatedSession;
    group.teaching_sessions = nextSessions;
    nextData[groupIdx] = group;
    updateLocalBlock(item.code, {reference_data: nextData});
  };

  const handleRemoveSession = (groupIdx, sIdx) => {
    if (readOnly) return;
    const nextData = [...referenceData];
    const group = {...nextData[groupIdx]};
    group.teaching_sessions = (group.teaching_sessions || []).filter(
      (_, idx) => idx !== sIdx,
    );
    nextData[groupIdx] = group;
    updateLocalBlock(item.code, {reference_data: nextData});
  };

  const currentSyllabus = useSyllabusStore((state) => state.currentSyllabus);
  const creditInfo = currentSyllabus?.subject?.credit;
  const theoryCredits = Number(creditInfo?.number_theory || 0);
  const practiceCredits = Number(creditInfo?.number_practice || 0);
  const expectedTotalHours = theoryCredits * 15 + practiceCredits * 30;

  const {hoursByName, totalTeachingHours} = useMemo(
    () => computeScheduleHours(referenceData),
    [referenceData],
  );

  const hourDeviationPercent =
    expectedTotalHours > 0
      ? Math.round(
          (Math.abs(totalTeachingHours - expectedTotalHours) /
            expectedTotalHours) *
            100,
        )
      : 0;
  const isDeviationHigh = expectedTotalHours > 0 && hourDeviationPercent > 20;

  return (
    <div className="w-full flex flex-col gap-6">
      {expectedTotalHours > 0 && (
        <div
          className={`p-4 rounded-xl border shadow-sm ${
            isDeviationHigh
              ? "bg-amber-50/70 border-amber-200"
              : "bg-blue-50/50 border-blue-100"
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-bold uppercase tracking-wider text-gray-700 flex items-center gap-2">
                <span>Định mức giờ giảng dạy (Quy định BR-05)</span>
                {isDeviationHigh ? (
                  <span className="text-[11px] bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full font-semibold">
                    Lệch {hourDeviationPercent}% (&gt;20%)
                  </span>
                ) : (
                  <span className="text-[11px] bg-green-100 text-green-700 px-2 py-0.5 rounded-full font-semibold">
                    Khớp định mức (±{hourDeviationPercent}%)
                  </span>
                )}
              </div>
              <div className="text-xs text-gray-500 mt-1">
                Số tín chỉ: {theoryCredits} LT + {practiceCredits} TH | Định mức
                quy định: <strong>{expectedTotalHours} giờ</strong>
              </div>
            </div>
            <div className="flex items-center gap-4 text-xs font-semibold flex-wrap">
              {activityTypes.map((t, idx) => {
                const meta = resolveActivityMeta(t.name, idx);
                return (
                  <span key={`${t.name}_${idx}`} className={meta.color}>
                    {meta.shortLabel}: {hoursByName[normalizeName(t.name)] || 0}h
                  </span>
                );
              })}
              <span className="text-purple-700 bg-white px-2.5 py-1 rounded-md border border-gray-200 shadow-xs">
                Tổng: {totalTeachingHours}h / {expectedTotalHours}h
              </span>
            </div>
          </div>
          {isDeviationHigh && (
            <WarningAlert
              compact
              message={`Cảnh báo BR-05: Tổng số giờ giảng dạy (${totalTeachingHours}h) đang lệch quá 20% so với định mức tín chỉ (${expectedTotalHours}h). Vui lòng điều chỉnh số giờ của các buổi học cho phù hợp.`}
              className="mt-2"
            />
          )}
        </div>
      )}
      {referenceData.map((group, groupIdx) => (
        <ScheduleGroupCard
          key={
            group.schedule_group?.id
              ? `sg_${group.schedule_group.id}`
              : `g_${groupIdx}`
          }
          group={group}
          groupIdx={groupIdx}
          cloOptions={cloOptions}
          assessmentOptions={assessmentOptions}
          materialOptions={materialOptions}
          activityTypes={activityTypes}
          readOnly={readOnly}
          onAddSession={() => handleAddSession(groupIdx)}
          onUpdateSession={(sIdx, updated) =>
            handleUpdateSession(groupIdx, sIdx, updated)
          }
          onRemoveSession={(sIdx) => handleRemoveSession(groupIdx, sIdx)}
        />
      ))}
    </div>
  );
};

export default memo(TeachingSessionEditor);
