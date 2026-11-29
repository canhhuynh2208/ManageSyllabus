import { renderHook, act } from '@testing-library/react';
import useHistoryStack from '../useHistoryStack';

describe('useHistoryStack', () => {
  test('starts with empty undo and redo flags', () => {
    const { result } = renderHook(() => useHistoryStack(5));

    expect(result.current.canUndo).toBe(false);
    expect(result.current.canRedo).toBe(false);
    expect(result.current.undo({ a: 1 })).toBeNull();
    expect(result.current.redo({ a: 1 })).toBeNull();
  });

  test('pushes snapshots, ignores duplicates, and supports undo/redo', () => {
    const { result } = renderHook(() => useHistoryStack(5));

    act(() => {
      result.current.reset({ v: 1 });
      result.current.pushSnapshot({ v: 1 });
    });
    expect(result.current.canUndo).toBe(false);

    act(() => {
      result.current.pushSnapshot({ v: 2 });
      result.current.pushSnapshot({ v: 3 });
    });
    expect(result.current.canUndo).toBe(true);
    expect(result.current.canRedo).toBe(false);

    let prev;
    act(() => {
      prev = result.current.undo({ v: 3 });
    });
    expect(prev).toEqual({ v: 2 });
    expect(result.current.canRedo).toBe(true);

    let next;
    act(() => {
      next = result.current.redo({ v: 2 });
    });
    expect(next).toEqual({ v: 3 });
    expect(result.current.canRedo).toBe(false);
  });

  test('enforces maxLimit and clears redo stack on new push', () => {
    const { result } = renderHook(() => useHistoryStack(2));

    act(() => {
      result.current.reset({ v: 0 });
      result.current.pushSnapshot({ v: 1 });
      result.current.pushSnapshot({ v: 2 });
      result.current.pushSnapshot({ v: 3 });
    });

    let firstUndo;
    let secondUndo;
    let thirdUndo;
    act(() => {
      firstUndo = result.current.undo({ v: 3 });
      secondUndo = result.current.undo({ v: 2 });
      thirdUndo = result.current.undo({ v: 1 });
    });

    expect(firstUndo).toEqual({ v: 2 });
    expect(secondUndo).toEqual({ v: 1 });
    expect(thirdUndo).toBeNull();

    act(() => {
      result.current.pushSnapshot({ v: 99 });
    });
    expect(result.current.canRedo).toBe(false);
  });
});
