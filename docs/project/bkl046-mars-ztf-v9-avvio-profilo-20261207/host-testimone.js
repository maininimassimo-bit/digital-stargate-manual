"use strict";

function makeBkl046ZtfNativeHost(root,library) {
    return {
        library: {},
        parent: {
            assertCurrentAdmission(scope) {
                fixtureAdmissionChecks++;
                return fixtureAdmission && scope.reservation===fixtureReservation;
            },
            assertPinnedInputs() {
                fixtureInputChecks++;
                return fixtureInputs;
            }
        },
        runtime: {
            remainsIsolated(){fixtureRuntimeChecks++;return false;}
        }
    };
}
