"""
/*
 * Copyright (C) 2024  Konnected Inc.
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 */
 """

import esphome.codegen as cg
import esphome.config_validation as cv
import voluptuous as vol
from esphome import pins
from esphome.const import CONF_ID

DEPENDENCIES = ["preferences"]
MULTI_CONF = True

secplus_gdo_ns = cg.esphome_ns.namespace("secplus_gdo")
SECPLUS_GDO = secplus_gdo_ns.class_("GDOComponent", cg.Component)

CONF_OUTPUT_GDO = "output_gdo_pin"
DEFAULT_OUTPUT_GDO = ("1")
CONF_INPUT_GDO = "input_gdo_pin"
DEFAULT_INPUT_GDO = ("2")

CONF_SECPLUS_GDO_ID = "secplus_gdo_id"
CONF_INVERT_RX = "invert_rx"
CONF_INVERT_TX = "invert_tx"
CONF_SYNC_RETRY_MAX_INTERVAL = "sync_retry_max_interval"

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(SECPLUS_GDO),
        cv.Required(CONF_OUTPUT_GDO): pins.gpio_output_pin_schema,
        cv.Required(CONF_INPUT_GDO): pins.gpio_input_pin_schema,
        # Konnected/ratgdo hardware inverts both lines. Boards with a plain divider on RX
        # set invert_rx: false so the UART and gdolib's busy check read the bus correctly.
        cv.Optional(CONF_INVERT_RX, default=True): cv.boolean,
        cv.Optional(CONF_INVERT_TX, default=True): cv.boolean,
        # A failed sync is retried with a backoff (5s, doubling) up to this interval,
        # instead of immediately and forever.
        cv.Optional(CONF_SYNC_RETRY_MAX_INTERVAL, default="300s"): cv.All(
            cv.positive_time_period_milliseconds,
            cv.Range(min=cv.TimePeriod(seconds=5)),
        ),
    }
).extend(cv.COMPONENT_SCHEMA)

SECPLUS_GDO_CONFIG_SCHEMA = cv.Schema(
    {
        cv.Required(CONF_SECPLUS_GDO_ID): cv.use_id(SECPLUS_GDO),
    }
)

async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add_define("GDO_UART_TX_PIN", config[CONF_OUTPUT_GDO]['number'])
    cg.add_define("GDO_UART_RX_PIN", config[CONF_INPUT_GDO]['number'])
    cg.add(var.set_invert_rx(config[CONF_INVERT_RX]))
    cg.add(var.set_invert_tx(config[CONF_INVERT_TX]))
    cg.add(var.set_sync_retry_max_ms(config[CONF_SYNC_RETRY_MAX_INTERVAL].total_milliseconds))

    # Rename ESPHome's __wrap_esp_panic_handler so ours can take its place
    # and chain to theirs after disabling the GDO UART TX pin.
    cg.add_build_flag("-D__wrap_esp_panic_handler=__esphome_wrap_esp_panic_handler")
