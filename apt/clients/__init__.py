# Copyright (c) 2026 ElectriCat
#
# Use of this software is governed by the Business Source License included
# in the LICENSE file.
#
# Change Date: 2030-08-06
#
# On the date above, in accordance with the Business Source License, use
# of this software will be governed by Apache License, Version 2.0.

"""APT 客户端模块。"""

from .base import FilePathConfig
from .browser import ChromeDriver

__all__ = ["FilePathConfig", "ChromeDriver"]