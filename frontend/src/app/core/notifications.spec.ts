import { describe, expect, it } from 'vitest';
import { consumeSse } from './notifications.store';

describe('notification stream decoding', () => {
  it('retains a split event until its next network chunk', () => {
    const first = consumeSse('id: 1\ndata: {"notification_id":1,"message":"Appro');
    expect(first.events).toHaveLength(0);
    const second = consumeSse(first.rest + 'ved"}\n\n');
    expect(second.events[0].message).toBe('Approved');
    expect(second.rest).toBe('');
  });
  it('ignores keep-alives and handles CRLF frames', () => {
    const result = consumeSse(
      ': keep-alive\r\n\r\nid: 2\r\ndata: {"notification_id":2,"message":"Paid"}\r\n\r\n',
    );
    expect(result.events.map((event) => event.notification_id)).toEqual([2]);
  });
  it('continues after malformed data', () => {
    expect(
      consumeSse('data: invalid\n\ndata: {"notification_id":3,"message":"Ready"}\n\n').events,
    ).toHaveLength(1);
  });
});
