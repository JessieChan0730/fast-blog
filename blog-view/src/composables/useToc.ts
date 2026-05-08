import { onBeforeUnmount, onMounted, ref } from 'vue'

export interface TocItem {
  id: string
  text: string
  level: number
}

/**
 * Build a flat ToC from headings (h2/h3) inside the given container ref.
 */
export function useToc(rootSelector = '.markdown-body') {
  const items = ref<TocItem[]>([])
  const activeId = ref<string>('')
  let observer: IntersectionObserver | null = null

  function clear() {
    observer?.disconnect()
    observer = null
    items.value = []
    activeId.value = ''
  }

  function build() {
    clear()
    const root = document.querySelector(rootSelector)
    if (!root) return
    const headings = root.querySelectorAll<HTMLHeadingElement>('h2, h3')
    items.value = Array.from(headings).map((h) => {
      if (!h.id) h.id = h.textContent?.trim().toLowerCase().replace(/\s+/g, '-') ?? ''
      return {
        id: h.id,
        text: h.textContent?.trim() ?? '',
        level: Number(h.tagName.substring(1)),
      }
    })

    observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) activeId.value = entry.target.id
        }
      },
      { rootMargin: '0px 0px -70% 0px', threshold: 0.1 },
    )
    headings.forEach((h) => observer?.observe(h))
  }

  onMounted(() => {
    // wait next tick so markdown is mounted
    setTimeout(build, 50)
  })

  onBeforeUnmount(clear)

  return { items, activeId, build, clear }
}
