# -*- Mode: makefile-gmake; tab-width: 4; indent-tabs-mode: t -*-
#
# This file is part of the LibreOffice project.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#

$(eval $(call gb_Dictionary_Dictionary,dict-az,dictionaries/az_AZ))

$(eval $(call gb_Dictionary_add_root_files,dict-az,\
	dictionaries/az_AZ/az_AZ.aff \
	dictionaries/az_AZ/az_AZ.dic \
	dictionaries/az_AZ/hyph_az_AZ.dic \
	dictionaries/az_AZ/README_az_AZ.txt \
	dictionaries/az_AZ/README_hyph_az_AZ.txt \
	dictionaries/az_AZ/LICENSE_az_AZ.txt \
	dictionaries/az_AZ/LICENSE_hyph_az_AZ.txt \
))

# vim: set noet sw=4 ts=4:
