import { expect, test } from 'vitest';
import {total} from '../src/fixture.mjs';
test('synthetic native vitest case', () => expect(total(2, 4)).toBe(6));
