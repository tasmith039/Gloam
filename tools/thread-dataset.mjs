#!/usr/bin/env node
// Prints a new Thread active operational dataset as the hex TLV string ESPHome and Home Assistant take: the
// `thread_tlv` in firmware/secrets.yaml, when a Gloam light is your border router and starts a network of its own.
//
//   node tools/thread-dataset.mjs        # channel 25
//   node tools/thread-dataset.mjs 15     # another channel (11-26): pick one clear of your Wi-Fi
//
// It holds the network's key: keep it out of git, like the rest of secrets.yaml.
import { randomBytes, randomInt } from 'node:crypto';

const channel = Number(process.argv[2] ?? 25);
if (!(channel >= 11 && channel <= 26)) {
  console.error('Thread channels run from 11 to 26.');
  process.exit(1);
}
const tlv = (kind, value) => Buffer.concat([Buffer.from([kind, value.length]), value]);
const be = (n, bytes) => { const b = Buffer.alloc(bytes); b.writeUIntBE(n, 0, bytes); return b; };
const panId = randomInt(0, 0xffff);                                       // 0xFFFF is the broadcast PAN
const dataset = Buffer.concat([
  tlv(0x0e, Buffer.concat([be(0, 2), be(1 << 16, 6)])),                   // active timestamp: 1 s
  tlv(0x00, Buffer.concat([Buffer.from([0]), be(channel, 2)])),           // channel page 0, channel
  tlv(0x35, Buffer.concat([Buffer.from([0, 4]), be(0x001fffe0, 4)])),     // channel mask: 11-26
  tlv(0x02, randomBytes(8)),                                              // extended PAN ID
  tlv(0x07, Buffer.concat([Buffer.from([0xfd]), randomBytes(7)])),        // mesh-local prefix, fdxx::/64
  tlv(0x05, randomBytes(16)),                                             // network key
  tlv(0x03, Buffer.from(`Gloam-${panId.toString(16).padStart(4, '0')}`)), // network name
  tlv(0x01, be(panId, 2)),                                                // PAN ID
  tlv(0x04, randomBytes(16)),                                             // PSKc
  tlv(0x0c, Buffer.from('02a0f7f8', 'hex')),                              // security policy: Thread's default
]).toString('hex');
console.log(dataset);
