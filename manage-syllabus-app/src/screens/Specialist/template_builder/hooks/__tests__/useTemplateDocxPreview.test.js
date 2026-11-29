import { renderHook, act } from '@testing-library/react';
import { message } from 'antd';
import TemplateStyleService from '../../../../../services/templateStyleService';
import useTemplateDocxPreview from '../useTemplateDocxPreview';

jest.mock('../../../../../services/templateStyleService', () => ({
  __esModule: true,
  default: {
    previewStyle: jest.fn(),
  },
}));

jest.mock('docx-preview', () => ({
  renderAsync: jest.fn(async (_blob, container) => {
    container.innerHTML =
      '<section class="docx-preview"><footer><span>0</span><span>/</span><span>0</span></footer></section>' +
      '<section class="docx-preview"><footer><span>0</span><span>/</span><span>0</span></footer></section>';
  }),
}));

describe('useTemplateDocxPreview', () => {
  beforeEach(() => {
    jest.spyOn(message, 'success').mockImplementation(() => {});
    jest.spyOn(message, 'warning').mockImplementation(() => {});
    jest.spyOn(message, 'error').mockImplementation(() => {});
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      blob: async () => new Blob(['docx']),
    });
  });

  afterEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
  });

  test('renders docx preview, updates page numbers, and toggles loading state', async () => {
    TemplateStyleService.previewStyle.mockResolvedValue({ preview_url: 'http://example.com/a.docx' });
    const setActionLoading = jest.fn();
    const { result } = renderHook(() =>
      useTemplateDocxPreview(7, [{ code: 'CREDIT', style_config: { bold: true }, config: {} }], {}, setActionLoading),
    );
    const container = document.createElement('div');
    result.current.docxContainerRef.current = container;

    await act(async () => {
      await result.current.handleOpenDocxPreviewModal();
    });

    expect(result.current.docxPreviewModalOpen).toBe(true);
    expect(result.current.previewUrl).toBe('http://example.com/a.docx');
    expect(result.current.hasDocxRendered).toBe(true);
    expect(container.textContent).toContain('1/2');
    expect(container.textContent).toContain('2/2');
    expect(setActionLoading).toHaveBeenCalledWith(true);
    expect(setActionLoading).toHaveBeenLastCalledWith(false);
  });

  test('warns when backend returns no preview_url and handles fetch error', async () => {
    TemplateStyleService.previewStyle.mockResolvedValue({});
    const { result } = renderHook(() => useTemplateDocxPreview(7, [], {}, jest.fn()));

    await act(async () => {
      await result.current.handlePreviewDocx();
    });
    expect(message.warning).toHaveBeenCalled();

    TemplateStyleService.previewStyle.mockResolvedValue({ preview_url: 'http://example.com/fail.docx' });
    global.fetch = jest.fn().mockResolvedValue({ ok: false });
    await act(async () => {
      await result.current.handlePreviewDocx();
    });
    expect(message.error).toHaveBeenCalled();
  });

  test('merges drawer overrides and triggers download anchor when previewUrl exists', async () => {
    TemplateStyleService.previewStyle.mockResolvedValue({ preview_url: 'http://example.com/p.docx' });
    const { result } = renderHook(() => useTemplateDocxPreview(7, [], { page_size: 'A4' }, jest.fn()));
    result.current.docxContainerRef.current = document.createElement('div');

    await act(async () => {
      await result.current.handlePreviewFromDrawer({ CREDIT: { bold: true } }, { CREDIT: { display_type: 'TEXT' } });
    });
    expect(TemplateStyleService.previewStyle).toHaveBeenCalledWith(
      7,
      expect.objectContaining({
        page_size: 'A4',
        block_styles: { CREDIT: { bold: true } },
        block_configs: { CREDIT: { display_type: 'TEXT' } },
      }),
    );

    const clickSpy = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    act(() => {
      result.current.handleDownloadDocx();
    });
    expect(clickSpy).toHaveBeenCalledTimes(1);
  });
});
