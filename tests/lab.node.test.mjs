import test from 'node:test';
import assert from 'node:assert/strict';
import {total} from '../src/fixture.mjs';
test('synthetic native node case', () => assert.equal(total(2, 4), 6));
