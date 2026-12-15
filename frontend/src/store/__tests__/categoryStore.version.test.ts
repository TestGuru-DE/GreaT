// Kategorie umbenennen: Versionsstand fuer die Konflikterkennung
import { renderHook, act } from '@testing-library/react'
import { useCategoryStore } from '../categoryStore'
import { useProjectHistory } from '../projectHistoryStore'
import { categoriesApi, valuesApi, renameApi, reorderApi, rulesApi, categoryPropertiesApi, logicalConstraintsApi } from '../../api/client'

vi.mock('../../api/client', () => ({
  categoriesApi: {
    list: vi.fn(),
    create: vi.fn(),
    delete: vi.fn(),
    updateProperties: vi.fn(),
    setDefault: vi.fn(),
    unsetDefault: vi.fn(),
  },
  valuesApi: {
    list: vi.fn(),
    create: vi.fn(),
    delete: vi.fn(),
    reorder: vi.fn(),
    createBulk: vi.fn(),
    updateBulk: vi.fn(),
    deleteBulk: vi.fn(),
  },
  renameApi: { category: vi.fn(), value: vi.fn() },
  rulesApi: { list: vi.fn().mockResolvedValue([]), create: vi.fn() },
  categoryPropertiesApi: { updateRiskWeight: vi.fn(), updateCategoryType: vi.fn() },
  logicalConstraintsApi: { list: vi.fn().mockResolvedValue([]), update: vi.fn() },
  oracleRulesApi: { list: vi.fn().mockResolvedValue([]), update: vi.fn(), create: vi.fn(), reorder: vi.fn() },
  reorderApi: { categories: vi.fn() },
  generateApi: {},
}))

const cat = (id: number, name: string) => ({ id, name, order_index: 0, category_type: 'standard', is_result: false })

describe('CategoryStore: Umbenennen mit Versionsstand', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useProjectHistory.getState().reset()
    vi.mocked(valuesApi.list).mockResolvedValue([])
  })

  test('sendet den bekannten Stand und uebernimmt den neuen', async () => {
    vi.mocked(categoriesApi.list).mockResolvedValue([{ ...cat(1, 'A'), version: 3 }] as never)
    vi.mocked(renameApi.category).mockResolvedValue({ ...cat(1, 'A2'), version: 4 } as never)
    const { result } = renderHook(() => useCategoryStore())
    await act(async () => {
      await result.current.fetchCategories(1)
      await result.current.renameCategory(1, 'A2')
    })
    expect(renameApi.category).toHaveBeenLastCalledWith(1, 'A2', 3)
    expect(result.current.categories[0].version).toBe(4)
  })

  test('nach Rueckgaengig gilt der neue Stand vom Server', async () => {
    vi.mocked(categoriesApi.list).mockResolvedValue([{ ...cat(1, 'A'), version: 0 }] as never)
    vi.mocked(renameApi.category).mockResolvedValueOnce({ ...cat(1, 'A2'), version: 1 } as never)
    vi.mocked(renameApi.category).mockResolvedValueOnce({ ...cat(1, 'A'), version: 2 } as never)
    vi.mocked(renameApi.category).mockResolvedValueOnce({ ...cat(1, 'B'), version: 3 } as never)
    const { result } = renderHook(() => useCategoryStore())
    await act(async () => {
      await result.current.fetchCategories(1)
      await result.current.renameCategory(1, 'A2')
    })
    vi.mocked(categoriesApi.list).mockResolvedValue([{ ...cat(1, 'A'), version: 2 }] as never)
    await act(async () => {
      await result.current.undo()
    })
    await act(async () => {
      await result.current.renameCategory(1, 'B')
    })
    expect(renameApi.category).toHaveBeenLastCalledWith(1, 'B', 2)
  })
})
