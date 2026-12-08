function desiredImgStack = Rescale3D(imgStack,desiredMin,desiredMax)

originalMinValue = double(min(min(min(imgStack))));
originalMaxValue = double(max(max(max(imgStack))));
originalRange = originalMaxValue - originalMinValue;
% Get a double image in the range desiredMin to desiredMax
desiredRange = desiredMax - desiredMin;
desiredImgStack = desiredRange * (double(imgStack) - originalMinValue) / originalRange + desiredMin;

end