import { describe, expect, it } from 'vitest';

import { defaultResponseInterceptor } from './preset-interceptors';

function response(data: any, status = 200) {
  return {
    config: { responseReturn: 'body' },
    data,
    status,
  } as any;
}

describe('defaultResponseInterceptor', () => {
  it('unwraps successful response envelopes in body mode', () => {
    const interceptor = defaultResponseInterceptor({
      codeField: 'code',
      dataField: 'data',
      successCode: 200,
    });

    const result = interceptor.fulfilled?.(
      response({ code: 200, msg: '请求成功', data: { id: 1 } }),
    );

    expect(result).toEqual({ id: 1 });
  });

  it('keeps raw bodies that do not use an envelope', () => {
    const interceptor = defaultResponseInterceptor({
      codeField: 'code',
      dataField: 'data',
      successCode: 200,
    });

    const result = interceptor.fulfilled?.(response({ id: 1 }));

    expect(result).toEqual({ id: 1 });
  });

  it('throws wrapped response envelopes with failed API codes', () => {
    const interceptor = defaultResponseInterceptor({
      codeField: 'code',
      dataField: 'data',
      successCode: 200,
    });

    expect(() =>
      interceptor.fulfilled?.(
        response({ code: 409, err: "username already taken: 'cheng'" }),
      ),
    ).toThrow();
  });
});
