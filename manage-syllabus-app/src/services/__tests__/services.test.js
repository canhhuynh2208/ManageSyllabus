import { authApis } from '../../config/Apis';
import TemplateStyleService from '../templateStyleService';
import BlockService, { previewInlineBlock } from '../blockService';
import CustomColumnService from '../customColumnService';
import HeaderFooterService from '../headerFooterService';
import SignatureService from '../signatureService';
import TeachingActivityService from '../teachingActivityService';

jest.mock('../../config/Apis', () => {
  const actual = jest.requireActual('../../config/Apis');
  return {
    ...actual,
    authApis: jest.fn(),
  };
});

describe('Frontend API Services', () => {
  let mockClient;

  beforeEach(() => {
    mockClient = {
      get: jest.fn(),
      post: jest.fn(),
      patch: jest.fn(),
      delete: jest.fn(),
    };
    authApis.mockReturnValue(mockClient);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  test('TemplateStyleService handles style config, notify/sync_syllabuses, preview, and guards', async () => {
    await expect(TemplateStyleService.getStyleConfig(null)).rejects.toThrow();
    await expect(TemplateStyleService.saveDraftStyle(null, {})).rejects.toThrow();
    await expect(TemplateStyleService.publishStyle(1, null)).rejects.toThrow();
    await expect(TemplateStyleService.uploadAndCleanDocx(1, null)).rejects.toThrow();
    await expect(TemplateStyleService.updateMainSectionStyle(1, null, {})).rejects.toThrow();

    mockClient.patch.mockResolvedValue({ data: { ok: true } });
    const res = await TemplateStyleService.saveDraftStyle(
      10,
      { font_name: 'Arial' },
      { notify: true, sync_syllabuses: true },
    );
    expect(res).toEqual({ ok: true });
    expect(mockClient.patch).toHaveBeenCalledWith(
      expect.stringContaining('/templates/10/'),
      { block_layout: { font_name: 'Arial' }, notify: true, sync_syllabuses: true },
    );

    mockClient.post.mockResolvedValue({ data: { preview_url: '/a.docx' } });
    await TemplateStyleService.previewStyle(10, { page: 'A4' }, 55);
    expect(mockClient.post).toHaveBeenCalledWith(
      expect.stringContaining('/templates/10/'),
      { syllabus_id: 55, block_layout: { page: 'A4' } },
    );
  });

  test('BlockService handles CRUD, batchSave, bulkSpacing, rollback, and previewInlineBlock', async () => {
    expect(await BlockService.getBlocks(null)).toEqual([]);
    expect(await BlockService.createBlock(null, {})).toBeNull();
    expect(await BlockService.deleteBlock(null)).toBe(false);
    expect(await previewInlineBlock(null, 1, {})).toBeNull();

    mockClient.post.mockResolvedValue({ data: { updated_count: 3 } });
    const bulkRes = await BlockService.bulkSpacing(5, { scope: 'all', dry_run: true });
    expect(bulkRes).toEqual({ updated_count: 3 });

    mockClient.post.mockResolvedValue({ data: { html: '<p>ok</p>' } });
    const previewRes = await previewInlineBlock(5, 9, { bold: true }, [], true, { display_type: 'TABLE' });
    expect(previewRes).toEqual({ html: '<p>ok</p>' });
    expect(mockClient.post).toHaveBeenCalledWith(
      '/templates/5/blocks/9/preview-inline/',
      {
        style_config: { bold: true },
        with_context: true,
        custom_columns: [],
        config: { display_type: 'TABLE' },
      },
    );
  });

  test('CustomColumnService handles custom columns and values with guards', async () => {
    expect(await CustomColumnService.getCustomColumns(null)).toEqual([]);
    expect(await CustomColumnService.saveCustomValues(null, [])).toBeNull();

    mockClient.get.mockResolvedValue({ data: [{ id: 1 }] });
    const cols = await CustomColumnService.getCustomColumns(3, 'credit');
    expect(cols).toEqual([{ id: 1 }]);
    expect(mockClient.get).toHaveBeenCalledWith(
      expect.stringContaining('/templates/3/'),
      { params: { table_code: 'credit' } },
    );

    mockClient.post.mockResolvedValue({ data: { saved: 2 } });
    expect(await CustomColumnService.saveCustomValues(8, [{ key: 'k', value: 'v' }])).toEqual({ saved: 2 });
  });

  test('HeaderFooterService, SignatureService, and TeachingActivityService delegate cleanly', async () => {
    expect(await HeaderFooterService.getHeaderFooter(null)).toEqual({});
    expect(await SignatureService.approveSyllabus(null)).toBeNull();
    expect(await SignatureService.checkValidationStatus(null)).toEqual({
      is_complete: false,
      missing_items: [],
    });

    mockClient.post.mockResolvedValue({ data: { status: 'Draft' } });
    await SignatureService.unapproveSyllabus(12, '  Thiếu CLO  ');
    expect(mockClient.post).toHaveBeenCalledWith(
      expect.stringContaining('/12/'),
      { reason: 'Thiếu CLO' },
    );

    mockClient.get.mockResolvedValue({ data: [{ id: 1, name: 'Offline' }] });
    expect(await TeachingActivityService.getScheduleGroups()).toEqual([{ id: 1, name: 'Offline' }]);

    mockClient.get.mockResolvedValue({ data: { invalid: true } });
    expect(await TeachingActivityService.getScheduleGroups()).toEqual([]);
  });
});
