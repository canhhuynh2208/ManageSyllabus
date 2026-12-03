import {useState, useRef, useCallback} from "react";

/**
 * So sánh nhanh hai snapshot trạng thái theo tham chiếu hoặc chuỗi JSON.
 *
 * @param {*} a - Snapshot thứ nhất.
 * @param {*} b - Snapshot thứ hai.
 * @returns {boolean} True nếu hai snapshot giống nhau.
 */
const areSnapshotsEqual = (a, b) => {
  if (a === b) return true;
  if (!a || !b) return false;
  return JSON.stringify(a) === JSON.stringify(b);
};

/**
 * Custom hook quản lý ngăn xếp lịch sử hoàn tác (undo) và làm lại (redo).
 *
 * @param {number} [maxLimit=40] - Số lượng snapshot tối đa lưu trong ngăn xếp undo.
 * @returns {{ pushSnapshot: Function, undo: Function, redo: Function, reset: Function, canUndo: boolean, canRedo: boolean }}
 */
export const useHistoryStack = (maxLimit = 40) => {
  const [canUndo, setCanUndo] = useState(false);
  const [canRedo, setCanRedo] = useState(false);
  const undoStackRef = useRef([]);
  const redoStackRef = useRef([]);
  const lastPushedRef = useRef(null);

  const syncFlags = useCallback(() => {
    setCanUndo(undoStackRef.current.length > 0);
    setCanRedo(redoStackRef.current.length > 0);
  }, []);

  /**
   * Ghi nhận một snapshot mới vào lịch sử nếu khác trạng thái gần nhất và xóa ngăn xếp redo.
   *
   * @param {*} snapshot - Trạng thái cần lưu.
   */
  const pushSnapshot = useCallback(
    (snapshot) => {
      if (!snapshot) return;
      if (areSnapshotsEqual(snapshot, lastPushedRef.current)) return;
      if (lastPushedRef.current !== null) {
        undoStackRef.current.push(lastPushedRef.current);
        if (undoStackRef.current.length > maxLimit) {
          undoStackRef.current.shift();
        }
      }
      lastPushedRef.current = snapshot;
      redoStackRef.current = [];
      syncFlags();
    },
    [maxLimit, syncFlags],
  );

  /**
   * Hoàn tác về snapshot trước đó và đẩy trạng thái hiện tại sang ngăn xếp redo.
   *
   * @param {*} currentSnapshot - Trạng thái hiện tại trước khi hoàn tác.
   * @returns {*|null} Snapshot trước đó hoặc null nếu không thể hoàn tác.
   */
  const undo = useCallback(
    (currentSnapshot) => {
      if (undoStackRef.current.length === 0) return null;
      const previous = undoStackRef.current.pop();
      if (currentSnapshot) {
        redoStackRef.current.push(currentSnapshot);
      }
      lastPushedRef.current = previous;
      syncFlags();
      return previous;
    },
    [syncFlags],
  );

  /**
   * Làm lại snapshot tiếp theo từ ngăn xếp redo và đẩy trạng thái hiện tại về undo.
   *
   * @param {*} currentSnapshot - Trạng thái hiện tại trước khi làm lại.
   * @returns {*|null} Snapshot kế tiếp hoặc null nếu không thể làm lại.
   */
  const redo = useCallback(
    (currentSnapshot) => {
      if (redoStackRef.current.length === 0) return null;
      const next = redoStackRef.current.pop();
      if (currentSnapshot) {
        undoStackRef.current.push(currentSnapshot);
      }
      lastPushedRef.current = next;
      syncFlags();
      return next;
    },
    [syncFlags],
  );

  /**
   * Xóa sạch lịch sử undo/redo và đặt lại mốc snapshot ban đầu.
   *
   * @param {*} [initialSnapshot=null] - Snapshot khởi tạo làm mốc so sánh.
   */
  const reset = useCallback(
    (initialSnapshot = null) => {
      undoStackRef.current = [];
      redoStackRef.current = [];
      lastPushedRef.current = initialSnapshot;
      syncFlags();
    },
    [syncFlags],
  );

  return {
    pushSnapshot,
    undo,
    redo,
    reset,
    canUndo,
    canRedo,
  };
};

export default useHistoryStack;
