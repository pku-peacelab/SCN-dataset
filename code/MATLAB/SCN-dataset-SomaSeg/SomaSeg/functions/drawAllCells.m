function drawAllCells(outputpath,MskSet)
    ROI = [];
    ROI.MskSet = MskSet;
    generateCellMap(outputpath,ROI);
    close all;
    RoiMskSet = ROI.MskSet;
    save([outputpath,'/RoiMskSet.mat'],'RoiMskSet');
end

