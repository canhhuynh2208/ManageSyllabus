import { renderHook, act } from '@testing-library/react';
import { message } from 'antd';
import useTemplateSections from '../useTemplateSections';

describe('useTemplateSections', () => {
  beforeEach(() => {
    jest.spyOn(message, 'success').mockImplementation(() => {});
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  const initialSections = [
    {
      id: 'sec-1',
      name: 'Thông tin chung',
      position: 1,
      sub_sections: [
        { id: 'sub-1', name: 'Tên môn', position: 1 },
        { id: 'sub-2', name: 'Số tín chỉ', position: 2 },
      ],
    },
    {
      id: 'sec-2',
      name: 'Mục tiêu',
      position: 2,
      sub_sections: [],
    },
  ];

  test('reorders main sections and sub sections on handleDragEnd and updates positions', () => {
    const setSections = jest.fn();
    const onMarkDirty = jest.fn();
    const { result } = renderHook(() =>
      useTemplateSections(initialSections, setSections, { name: 'Tpl 1' }, jest.fn(), onMarkDirty),
    );

    act(() => {
      result.current.handleDragEnd({ active: { id: 'sec-1' }, over: { id: 'sec-2' } });
    });
    expect(setSections).toHaveBeenCalledTimes(1);
    const reorderedMain = setSections.mock.calls[0][0];
    expect(reorderedMain.map((s) => `${s.id}:${s.position}`)).toEqual(['sec-2:1', 'sec-1:2']);
    expect(onMarkDirty).toHaveBeenCalledTimes(1);

    act(() => {
      result.current.handleDragEnd({ active: { id: 'sub-1' }, over: { id: 'sub-2' } });
    });
    const reorderedSubs = setSections.mock.calls[1][0][0].sub_sections;
    expect(reorderedSubs.map((s) => `${s.id}:${s.position}`)).toEqual(['sub-2:1', 'sub-1:2']);
  });

  test('adds, renames, and removes main and sub sections', () => {
    const setSections = jest.fn();
    const setMeta = jest.fn();
    const onMarkDirty = jest.fn();
    const { result } = renderHook(() =>
      useTemplateSections(initialSections, setSections, { name: 'Tpl 1' }, setMeta, onMarkDirty),
    );

    act(() => {
      result.current.handleAddMainSection({ id: 'sec-3', name: 'Đánh giá', position: 3 });
      result.current.handleRemoveMainSection('sec-1');
      result.current.handleUpdateSectionName('sec-1', 'Thông tin mới');
      result.current.handleAddSubSection('sec-2', { id: 'sub-3', name: 'CLO', position: 1 });
      result.current.handleRemoveSubSection('sec-1', 'sub-1');
      result.current.handleUpdateSubName('sec-1', 'sub-2', 'Tín chỉ mới');
      result.current.handleUpdateTemplateName('Tpl 2');
    });

    expect(setSections).toHaveBeenCalledTimes(6);
    expect(setMeta).toHaveBeenCalledWith({ name: 'Tpl 2' });
    expect(onMarkDirty).toHaveBeenCalledTimes(7);
  });

  test('ignores no-op renames and invalid drag events', () => {
    const setSections = jest.fn();
    const setMeta = jest.fn();
    const onMarkDirty = jest.fn();
    const { result } = renderHook(() =>
      useTemplateSections(initialSections, setSections, { name: 'Tpl 1' }, setMeta, onMarkDirty),
    );

    act(() => {
      result.current.handleDragEnd({ active: { id: 'sec-1' }, over: null });
      result.current.handleDragEnd({ active: { id: 'sec-1' }, over: { id: 'sec-1' } });
      result.current.handleUpdateSectionName('sec-1', 'Thông tin chung');
      result.current.handleUpdateSubName('sec-1', 'sub-1', 'Tên môn');
      result.current.handleUpdateTemplateName('Tpl 1');
    });

    expect(setSections).not.toHaveBeenCalled();
    expect(setMeta).not.toHaveBeenCalled();
    expect(onMarkDirty).not.toHaveBeenCalled();
  });
});
