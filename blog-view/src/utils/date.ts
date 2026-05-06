import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'
import relativeTime from 'dayjs/plugin/relativeTime'

dayjs.extend(relativeTime)

export function formatDate(input: string | Date | number, fmt = 'YYYY-MM-DD') {
  return dayjs(input).format(fmt)
}

export function fromNow(input: string | Date | number, locale = 'zh-cn') {
  return dayjs(input).locale(locale).fromNow()
}
