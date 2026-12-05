import { renderHook, act } from '@testing-library/react';
import useHistoryStack from '../useHistoryStack';

describe('useHistoryStack', () => {
  test('undo and redo cycle returns previous and next snapshots', () => {
    const { result } = renderHook(() => useHistoryStack(3));

    act(() => {
      result.current.reset({ a: 1 });
      result.current.pushSnapshot({ a: 2 });
    });
    expect(result.current.canUndo).toBe(true);

    let prev;
    act(() => {
      prev = result.current.undo({ a: 2 });
    });
    expect(prev).toEqual({ a: 1 });
    expect(result.current.canRedo).toBe(true);

    let next;
    act(() => {
      next = result.current.redo({ a: 1 });
    });
    expect(next).toEqual({ a: 2 });
  });

  test('ignores duplicate snapshot identical to top of stack', () => {
    const { result } = renderHook(() => useHistoryStack(5));

    act(() => {
      result.current.reset({ a: 1 });
      result.current.pushSnapshot({ a: 1 });
    });
    expect(result.current.canUndo).toBe(false);
  });

  test('enforces maxSize limit by dropping oldest entries', () => {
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
  });

  test('undo and redo on empty stacks return null safely', () => {
    const { result } = renderHook(() => useHistoryStack(5));

    expect(result.current.undo({ a: 1 })).toBeNull();
    expect(result.current.redo({ a: 1 })).toBeNull();
  });

  test('reset clears both past and future stacks', () => {
    const { result } = renderHook(() => useHistoryStack(5));

    act(() => {
      result.current.reset({ a: 1 });
      result.current.pushSnapshot({ a: 2 });
      result.current.undo({ a: 2 });
    });
    expect(result.current.canRedo).toBe(true);

    act(() => {
      result.current.reset({ a: 10 });
    });
    expect(result.current.canUndo).toBe(false);
    expect(result.current.canRedo).toBe(false);
  });
});
